"""drop_initial_credentials_and_fix_refresh_token_hash

删除 initial_credentials 表（功能已由 must_change_password 标志位 + 审计日志覆盖）。
refresh_tokens.refresh_token_hash 字段注释更新（存储方式从 bcrypt 改为 sha256，
数据库列类型不变，无需 DDL 变更，但需要在部署时清空旧 token 数据）。

Revision ID: a1b2c3d4e5f6
Revises: f9bf510448ed
Create Date: 2026-05-18 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "48afbbcd0a8b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 删除 initial_credentials 表
    op.drop_table("initial_credentials")

    # 2. refresh_token_hash 改为 sha256（64 字符 hex），旧 bcrypt 数据无法兼容，
    #    需要清空旧 token 强制用户重新登录。
    #    列长度从 255 缩短到 64（sha256 hex 固定 64 字符）。
    op.alter_column(
        "refresh_tokens",
        "refresh_token_hash",
        existing_type=mysql.VARCHAR(length=255),
        type_=sa.String(length=64),
        comment="Refresh Token 的 sha256 哈希值（hex，64字符），支持数据库直查",
        existing_nullable=False,
    )

    # 3. 清空旧的 bcrypt refresh token 数据，强制所有用户重新登录
    #    （旧 bcrypt hash 与新 sha256 hash 不兼容，保留旧数据会导致所有 refresh 请求失败）
    op.execute("DELETE FROM refresh_tokens")


def downgrade() -> None:
    # 恢复 refresh_token_hash 列长度
    op.alter_column(
        "refresh_tokens",
        "refresh_token_hash",
        existing_type=sa.String(length=64),
        type_=mysql.VARCHAR(length=255),
        comment="Refresh Token的哈希值(防泄漏)",
        existing_nullable=False,
    )

    # 重建 initial_credentials 表
    op.create_table(
        "initial_credentials",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("credential_hash", sa.String(length=255), nullable=False),
        sa.Column("credential_type", sa.String(length=32), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
    )
    op.create_index("ix_initial_credentials_user_id", "initial_credentials", ["user_id"])
