import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Alembic Config 对象
config = context.config

# 日志配置
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 导入所有 Model，让 autogenerate 能检测到表变更
# 注意：每新增 Model 都要在这里导入
from app.core.database import Base  # noqa: E402
from app.core.config import settings  # noqa: E402
import app.models  # noqa: E402, F401  # 导入所有 model

target_metadata = Base.metadata

# 从 .env 读取数据库 URL，覆盖 alembic.ini 里的占位符
# aiomysql 是异步驱动，迁移时用同步驱动 pymysql
def get_sync_url() -> str:
    url = settings.DATABASE_URL
    # 将异步驱动替换为同步驱动用于 offline/online 迁移
    return url.replace("mysql+aiomysql://", "mysql+pymysql://")


config.set_main_option("sqlalchemy.url", get_sync_url())


def run_migrations_offline() -> None:
    """离线模式：只输出 SQL，不连接数据库"""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """在线异步模式"""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
