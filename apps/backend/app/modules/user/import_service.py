"""
学生批量导入服务。

实现设计文档 §5 定义的完整幂等与去重策略：
  1. 字段标准化
  2. row_hash 行内去重（完全重复行 → skipped）
  3. import_match_key 同文件疑似重复检测（同文件 key 重复 → failed）
  4. 分层匹配存量数据：强身份 → 账号唯一字段 → 软匹配
  5. 按导入模式（create_only / upsert）决定创建或更新
"""

import hashlib
import os
import secrets
import unicodedata
import uuid
from typing import Optional

import openpyxl
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BusinessException
from app.core.security import hash_password
from app.modules.system.models import AuditLog, UploadedFile
from app.modules.user.models import StudentProfile, User, UserImportBatch, UserImportRow
from app.modules.user.repository import (
    ImportRepository,
    StudentProfileRepository,
    UserRepository,
)
from app.modules.user.schemas.import_schema import UserImportBatchResponse, UserImportRowDTO
from app.shared.enums.error_code import ErrorCode

# 年级中文/数字 → 整数映射
GRADE_MAP: dict[str, int] = {
    "一年级": 1, "二年级": 2, "三年级": 3, "四年级": 4, "五年级": 5, "六年级": 6,
    "七年级": 7, "八年级": 8, "九年级": 9,
    "初一": 7, "初二": 8, "初三": 9,
    "高一": 10, "高二": 11, "高三": 12,
    **{str(i): i for i in range(1, 13)},
}

# 可变档案字段（upsert 模式下允许更新）
_MUTABLE_PROFILE_FIELDS = (
    "real_name", "nickname", "real_student_no", "grade",
    "learning_stage", "school_text", "class_text", "remark",
)


# ---------------------------------------------------------------------------
# 字段标准化工具
# ---------------------------------------------------------------------------

def _normalize_field(value: object) -> str | None:
    """标准化单个字段：去空格、全角转半角、合并连续空白、空字符串转 None。"""
    if value is None:
        return None
    text = str(value).strip()
    # 全角数字/字母转半角
    text = unicodedata.normalize("NFKC", text)
    # 合并连续空白
    import re
    text = re.sub(r"\s+", " ", text).strip()
    return text if text else None


def _compute_row_hash(normalized: dict) -> str:
    """对标准化后的行数据计算 sha256，用于行内完全重复检测。"""
    canonical = "|".join(
        f"{k}={normalized.get(k) or ''}"
        for k in sorted(normalized.keys())
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _compute_import_match_key(
    school: str | None,
    class_: str | None,
    real_student_no: str | None,
    real_name: str | None,
) -> str | None:
    """生成软匹配键。四个字段必须全部存在才生成，否则返回 None。"""
    if not all([school, class_, real_student_no, real_name]):
        return None
    raw = f"{school}|{class_}|{real_student_no}|{real_name}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# 主服务
# ---------------------------------------------------------------------------

class UserImportService:
    """
    负责处理 Excel 学生名单批量导入的服务。
    包括文件解析、数据清洗、幂等去重以及批量写入。
    """

    def __init__(self, db: AsyncSession, redis: Redis):
        self.db = db
        self.user_repo = UserRepository(db)
        self.profile_repo = StudentProfileRepository(db)
        self.import_repo = ImportRepository(db)
        self.redis = redis

    # ------------------------------------------------------------------
    # 公开接口
    # ------------------------------------------------------------------

    async def import_students(
        self, file_id: int, operator_id: int, mode: str = "create_only"
    ) -> UserImportBatchResponse:
        """同步执行 Excel 学生名单导入。

        Args:
            file_id: 已上传文件的 ID（purpose 必须为 student_import）。
            operator_id: 执行导入的管理员 user_id。
            mode: 导入模式，create_only（默认）或 upsert。
        """
        uploaded_file = await self._get_and_validate_file(file_id, operator_id)
        file_path = self._resolve_file_path(uploaded_file)

        try:
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            sheet = wb.active
        except Exception:
            raise BusinessException(
                message="Invalid Excel file format. Must be .xlsx",
                code=ErrorCode.VALIDATION_ERROR.value,
            )

        all_rows = list(sheet.iter_rows(values_only=True))
        if not all_rows or len(all_rows) < 2:
            raise BusinessException(
                message="Excel is empty or missing data rows",
                code=ErrorCode.VALIDATION_ERROR.value,
            )

        headers = [str(h).strip() if h else "" for h in all_rows[0]]
        col = self._parse_column_indices(headers)

        # 初始化批次记录
        batch = UserImportBatch(
            file_id=file_id,
            file_name=uploaded_file.original_name,
            file_hash=uploaded_file.sha256 or "",
            operator_user_id=operator_id,
            status="processing",
            total_count=0,
            success_count=0,
            failed_count=0,
            skipped_count=0,
        )
        batch = await self.import_repo.create_batch(batch)
        await self.db.flush()

        import_rows: list[UserImportRow] = []
        success_count = failed_count = skipped_count = 0

        # 内存字典：row 对象 id → 明文初始密码，仅在本次请求生命周期内存在
        row_passwords: dict[int, str] = {}

        # 文件内去重状态（row_hash → 首次出现行号；import_match_key → 首次出现行号）
        seen_row_hashes: dict[str, int] = {}
        seen_match_keys: dict[str, int] = {}
        # 文件内用户名/手机号唯一性检查
        seen_usernames: dict[str, int] = {}
        seen_phones: dict[str, int] = {}

        for row_idx, raw_row in enumerate(all_rows[1:], start=2):
            if not any(raw_row):
                continue  # 跳过空行

            # --- 字段提取与标准化 ---
            normalized = self._normalize_row(raw_row, col)
            real_name = normalized.get("real_name")
            grade_str = normalized.get("grade")

            if not real_name or not grade_str:
                import_rows.append(self._make_row(batch.id, row_idx, "", normalized, status="failed", message="缺少姓名或年级"))
                failed_count += 1
                continue

            grade_int = GRADE_MAP.get(grade_str)
            if not grade_int:
                import_rows.append(self._make_row(batch.id, row_idx, "", normalized, status="failed", message=f"无法识别的年级格式: {grade_str}"))
                failed_count += 1
                continue

            row_hash = _compute_row_hash(normalized)
            match_key = _compute_import_match_key(
                normalized.get("school_text"),
                normalized.get("class_text"),
                normalized.get("real_student_no"),
                real_name,
            )

            # --- 行内去重：完全重复行 → skipped ---
            if row_hash in seen_row_hashes:
                import_rows.append(self._make_row(
                    batch.id, row_idx, row_hash, normalized,
                    status="skipped",
                    message=f"与第 {seen_row_hashes[row_hash]} 行完全重复，已跳过",
                ))
                skipped_count += 1
                continue
            seen_row_hashes[row_hash] = row_idx

            # --- 同文件 import_match_key 重复 → failed（需人工确认） ---
            if match_key and match_key in seen_match_keys:
                import_rows.append(self._make_row(
                    batch.id, row_idx, row_hash, normalized,
                    status="failed",
                    message=f"与第 {seen_match_keys[match_key]} 行疑似同一学生（软匹配键重复），需人工确认",
                ))
                failed_count += 1
                continue
            if match_key:
                seen_match_keys[match_key] = row_idx

            username = normalized.get("username")
            phone = normalized.get("phone")

            # --- 同文件用户名/手机号唯一性 ---
            if username and username in seen_usernames:
                import_rows.append(self._make_row(
                    batch.id, row_idx, row_hash, normalized,
                    status="failed",
                    message=f"账号 {username} 在文件中重复（第 {seen_usernames[username]} 行）",
                ))
                failed_count += 1
                continue
            if phone and phone in seen_phones:
                import_rows.append(self._make_row(
                    batch.id, row_idx, row_hash, normalized,
                    status="failed",
                    message=f"手机号 {phone} 在文件中重复（第 {seen_phones[phone]} 行）",
                ))
                failed_count += 1
                continue

            if username:
                seen_usernames[username] = row_idx
            if phone:
                seen_phones[phone] = row_idx

            # --- 分层匹配存量数据 ---
            matched_user, matched_profile, match_msg = await self._match_existing(
                normalized, match_key
            )

            if matched_user is not None:
                # 找到已有学生
                if mode == "upsert" and matched_profile:
                    await self._update_profile(matched_profile, normalized, grade_int)
                    import_rows.append(self._make_row(
                        batch.id, row_idx, row_hash, normalized,
                        status="updated",
                        message=f"已更新学生档案（{match_msg}）",
                        matched_user_id=matched_user.id,
                        import_match_key=match_key,
                    ))
                    success_count += 1
                else:
                    import_rows.append(self._make_row(
                        batch.id, row_idx, row_hash, normalized,
                        status="skipped",
                        message=f"学生已存在，跳过（{match_msg}）",
                        matched_user_id=matched_user.id,
                        import_match_key=match_key,
                    ))
                    skipped_count += 1
                continue

            if match_msg and match_msg.startswith("ERROR"):
                # 软匹配命中多条，无法安全处理
                import_rows.append(self._make_row(
                    batch.id, row_idx, row_hash, normalized,
                    status="failed",
                    message=match_msg,
                    import_match_key=match_key,
                ))
                failed_count += 1
                continue

            # --- 创建新学生 ---
            if not username:
                username = f"stu_{secrets.token_hex(4)}"

            # 再次检查数据库中用户名/手机号冲突（防止文件内未重复但库中已有）
            if await self.user_repo.get_user_by_username(username):
                import_rows.append(self._make_row(
                    batch.id, row_idx, row_hash, normalized,
                    status="failed",
                    message=f"账号 {username} 已存在于系统中",
                ))
                failed_count += 1
                continue

            if phone and await self.user_repo.get_user_by_phone(phone):
                import_rows.append(self._make_row(
                    batch.id, row_idx, row_hash, normalized,
                    status="failed",
                    message=f"手机号 {phone} 已存在于系统中",
                ))
                failed_count += 1
                continue

            raw_password = secrets.token_urlsafe(8)
            user = User(
                account_type="student",
                username=username,
                phone=phone,
                password_hash=hash_password(raw_password),
                status="active",
                must_change_password=True,
                created_by=operator_id,
            )
            self.db.add(user)
            await self.db.flush()

            profile = StudentProfile(
                user_id=user.id,
                student_code=uuid.uuid4().hex[:12],
                real_name=real_name,
                nickname=normalized.get("nickname"),
                real_student_no=normalized.get("real_student_no"),
                grade=grade_int,
                learning_stage=normalized.get("learning_stage"),
                school_text=normalized.get("school_text"),
                class_text=normalized.get("class_text"),
                import_match_key=match_key,
                status="active",
            )
            self.db.add(profile)
            await self.db.flush()

            row = self._make_row(
                batch.id, row_idx, row_hash, normalized,
                status="success",
                message="导入成功",
                created_user_id=user.id,
                created_profile_id=profile.id,
                import_match_key=match_key,
            )
            import_rows.append(row)
            # 明文初始密码只在内存中保留，不写入数据库任何字段。
            # 组装响应 DTO 时注入 initial_password，随本次 HTTP 响应返回给管理员后即丢弃。
            row_passwords[id(row)] = raw_password
            success_count += 1

        # 批量写入明细
        await self.import_repo.create_rows(import_rows)

        # 更新批次统计
        batch.status = "completed"
        batch.total_count = success_count + failed_count + skipped_count
        batch.success_count = success_count
        batch.failed_count = failed_count
        batch.skipped_count = skipped_count
        await self.import_repo.update_batch(batch)

        self.db.add(AuditLog(
            operator_user_id=operator_id,
            action="import_students",
            target_type="import_batch",
            target_id=batch.id,
            result="success",
            metadata_={
                "total": batch.total_count,
                "success": success_count,
                "failed": failed_count,
                "skipped": skipped_count,
                "mode": mode,
            },
        ))
        await self.db.commit()

        details_dto = [
            UserImportRowDTO(
                row_no=r.row_no,
                status=r.status,
                message=r.message,
                created_user_id=r.created_user_id,
                # 从内存字典取出明文密码注入响应，不来自数据库
                initial_password=row_passwords.get(id(r)),
            )
            for r in import_rows
        ]
        return UserImportBatchResponse(
            id=batch.id,
            file_name=batch.file_name,
            status=batch.status,
            total_count=batch.total_count,
            success_count=batch.success_count,
            failed_count=batch.failed_count,
            skipped_count=batch.skipped_count,
            created_at=batch.created_at,
            details=details_dto,
        )

    async def get_batch(self, batch_id: int) -> UserImportBatchResponse:
        batch = await self.import_repo.get_batch_by_id(batch_id)
        if not batch:
            raise BusinessException(message="Batch not found", code=ErrorCode.NOT_FOUND.value)
        return UserImportBatchResponse(
            id=batch.id,
            file_name=batch.file_name,
            status=batch.status,
            total_count=batch.total_count,
            success_count=batch.success_count,
            failed_count=batch.failed_count,
            skipped_count=batch.skipped_count,
            created_at=batch.created_at,
            details=[],
        )

    async def get_batch_rows(self, batch_id: int) -> list[UserImportRowDTO]:
        rows = await self.import_repo.get_rows_by_batch_id(batch_id)
        return [UserImportRowDTO.model_validate(r) for r in rows]

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    async def _get_and_validate_file(self, file_id: int, operator_id: int) -> UploadedFile:
        """校验文件存在、用途正确、上传人为当前管理员。"""
        stmt = select(UploadedFile).where(UploadedFile.id == file_id)
        result = await self.db.execute(stmt)
        uploaded_file = result.scalar_one_or_none()

        if not uploaded_file:
            raise BusinessException(message="Upload file not found", code=ErrorCode.NOT_FOUND.value)

        if uploaded_file.purpose != "student_import":
            raise BusinessException(
                message="File purpose must be 'student_import'",
                code=ErrorCode.VALIDATION_ERROR.value,
            )

        if uploaded_file.file_category != "document":
            raise BusinessException(
                message="File category must be 'document'",
                code=ErrorCode.VALIDATION_ERROR.value,
            )

        if uploaded_file.uploader_user_id != operator_id:
            raise BusinessException(
                message="You can only import files uploaded by yourself",
                code=ErrorCode.FORBIDDEN.value,
            )

        return uploaded_file

    def _resolve_file_path(self, uploaded_file: UploadedFile) -> str:
        """将 object_key 还原为本地绝对路径。"""
        path = os.path.join(settings.UPLOAD_DIR, uploaded_file.object_key)
        if not os.path.exists(path):
            raise BusinessException(
                message="Import file not found on disk",
                code=ErrorCode.NOT_FOUND.value,
            )
        return path

    def _parse_column_indices(self, headers: list[str]) -> dict[str, int]:
        """解析表头，返回列名 → 列索引映射。必填列缺失时抛出异常。"""
        required = {"姓名", "年级"}
        missing = required - set(headers)
        if missing:
            raise BusinessException(
                message=f"Excel 缺少必填列: {', '.join(missing)}",
                code=ErrorCode.VALIDATION_ERROR.value,
            )
        optional = ["账号", "手机号", "学校", "班级", "真实学号", "昵称", "学习阶段", "备注"]
        col: dict[str, int] = {
            "real_name": headers.index("姓名"),
            "grade": headers.index("年级"),
        }
        mapping = {
            "账号": "username",
            "手机号": "phone",
            "学校": "school_text",
            "班级": "class_text",
            "真实学号": "real_student_no",
            "昵称": "nickname",
            "学习阶段": "learning_stage",
            "备注": "remark",
        }
        for cn, en in mapping.items():
            if cn in headers:
                col[en] = headers.index(cn)
        return col

    def _normalize_row(self, raw_row: tuple, col: dict[str, int]) -> dict[str, str | None]:
        """提取并标准化一行数据。"""
        def _get(key: str) -> str | None:
            idx = col.get(key)
            if idx is None or idx >= len(raw_row):
                return None
            return _normalize_field(raw_row[idx])

        return {
            "real_name": _get("real_name"),
            "grade": _get("grade"),
            "username": _get("username"),
            "phone": _get("phone"),
            "school_text": _get("school_text"),
            "class_text": _get("class_text"),
            "real_student_no": _get("real_student_no"),
            "nickname": _get("nickname"),
            "learning_stage": _get("learning_stage"),
            "remark": _get("remark"),
        }

    async def _match_existing(
        self,
        normalized: dict,
        match_key: str | None,
    ) -> tuple[Optional[User], Optional[StudentProfile], str]:
        """分层匹配存量学生。

        返回 (user, profile, message)：
          - user 不为 None 表示找到匹配学生
          - message 以 "ERROR:" 开头表示匹配失败（如软匹配命中多条）
          - user 为 None 且 message 不以 ERROR 开头表示未找到，应创建新学生
        """
        username = normalized.get("username")
        phone = normalized.get("phone")

        # 1. 账号唯一字段匹配：用户名
        if username:
            user = await self.user_repo.get_user_by_username(username)
            if user:
                if user.account_type != "student":
                    return None, None, "ERROR: 用户名匹配到非学生账号，跳过"
                profile = await self.profile_repo.get_profile_by_user_id(user.id)
                return user, profile, "用户名匹配"

        # 2. 账号唯一字段匹配：手机号
        if phone:
            user = await self.user_repo.get_user_by_phone(phone)
            if user:
                if user.account_type != "student":
                    return None, None, "ERROR: 手机号匹配到非学生账号，跳过"
                profile = await self.profile_repo.get_profile_by_user_id(user.id)
                return user, profile, "手机号匹配"

        # 3. 软匹配：import_match_key
        if match_key:
            profiles = await self.profile_repo.get_profiles_by_import_match_key(match_key)
            if len(profiles) == 1:
                profile = profiles[0]
                user = await self.user_repo.get_user_by_id(profile.user_id)
                if user:
                    return user, profile, "软匹配（学校+班级+学号+姓名）"
            elif len(profiles) > 1:
                return None, None, f"ERROR: 软匹配命中 {len(profiles)} 条记录，无法安全处理，需人工确认"

        return None, None, ""

    async def _update_profile(
        self, profile: StudentProfile, normalized: dict, grade_int: int
    ) -> None:
        """upsert 模式下更新可变档案字段。"""
        profile.real_name = normalized.get("real_name") or profile.real_name
        profile.nickname = normalized.get("nickname") or profile.nickname
        profile.real_student_no = normalized.get("real_student_no") or profile.real_student_no
        profile.grade = grade_int
        profile.learning_stage = normalized.get("learning_stage") or profile.learning_stage
        profile.school_text = normalized.get("school_text") or profile.school_text
        profile.class_text = normalized.get("class_text") or profile.class_text
        profile.remark = normalized.get("remark") or profile.remark
        await self.profile_repo.update_profile(profile)

    @staticmethod
    def _make_row(
        batch_id: int,
        row_no: int,
        row_hash: str,
        normalized: dict,
        *,
        status: str,
        message: str | None = None,
        matched_user_id: int | None = None,
        created_user_id: int | None = None,
        created_profile_id: int | None = None,
        import_match_key: str | None = None,
    ) -> UserImportRow:
        return UserImportRow(
            batch_id=batch_id,
            row_no=row_no,
            row_hash=row_hash,
            raw_data=normalized,
            normalized_data=normalized,
            import_match_key=import_match_key,
            matched_user_id=matched_user_id,
            created_user_id=created_user_id,
            created_profile_id=created_profile_id,
            status=status,
            message=message,
        )
