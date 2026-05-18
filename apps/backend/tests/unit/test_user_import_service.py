import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.modules.user.import_service import UserImportService
from app.modules.user.models import UserImportBatch


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    db.execute = AsyncMock()
    return db


@pytest.fixture
def mock_redis():
    return AsyncMock()


@pytest.fixture
def import_service(mock_db, mock_redis):
    service = UserImportService(mock_db, mock_redis)
    service.user_repo = AsyncMock()
    service.profile_repo = AsyncMock()
    service.import_repo = AsyncMock()
    return service


def _make_uploaded_file_mock(purpose="student_import", file_category="document", uploader_user_id=1):
    mock = MagicMock()
    mock.purpose = purpose
    mock.file_category = file_category
    mock.uploader_user_id = uploader_user_id
    mock.object_key = "student_import/2026/05/123.xlsx"
    mock.original_name = "students.xlsx"
    mock.sha256 = "dummy_hash"
    return mock


@pytest.mark.asyncio
async def test_import_students_invalid_format(import_service):
    """非法 Excel 格式应抛出异常。"""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = _make_uploaded_file_mock()
    import_service.db.execute.return_value = mock_result

    with patch("os.path.exists", return_value=True), \
         patch("openpyxl.load_workbook", side_effect=Exception("Invalid Format")):
        with pytest.raises(Exception):
            await import_service.import_students(file_id=1, operator_id=1)


@pytest.mark.asyncio
async def test_import_students_success(import_service):
    """正常导入一行学生数据，应返回 success 状态。"""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = _make_uploaded_file_mock()
    import_service.db.execute.return_value = mock_result

    with patch("os.path.exists", return_value=True), \
         patch("openpyxl.load_workbook") as mock_load:
        mock_wb = MagicMock()
        mock_sheet = MagicMock()
        mock_load.return_value = mock_wb
        mock_wb.active = mock_sheet

        mock_sheet.iter_rows.return_value = [
            ["姓名", "年级", "账号", "手机号"],
            ["张三", "一年级", "zhangsan", "13800138000"],
        ]

        from datetime import datetime
        import_service.import_repo.create_batch.return_value = UserImportBatch(
            id=1,
            file_name="students.xlsx",
            skipped_count=0,
            created_at=datetime.now(),
        )
        import_service.user_repo.get_user_by_username.return_value = None
        import_service.user_repo.get_user_by_phone.return_value = None
        import_service.profile_repo.get_profiles_by_import_match_key.return_value = []

        response = await import_service.import_students(file_id=1, operator_id=1)

        assert response.total_count == 1
        assert response.success_count == 1
        assert response.status == "completed"
        assert len(response.details) == 1
        assert response.details[0].status == "success"
