import asyncio
import os
import secrets
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

async def init_admin():
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker
    from app.core.config import settings
    from app.modules.user.models import User, AdminSecuritySetting
    
    engine = create_async_engine(settings.DATABASE_URL)
    async_session = sessionmaker(engine, class_=AsyncSession)
    
    username = os.getenv("INIT_ADMIN_USERNAME", "admin")
    password = os.getenv("INIT_ADMIN_PASSWORD")
    confirm_password = os.getenv("INIT_ADMIN_CONFIRM_PASSWORD")
    
    generated_pwd = False
    generated_confirm = False
    
    if not password:
        password = secrets.token_urlsafe(12)
        generated_pwd = True
        
    if not confirm_password:
        confirm_password = secrets.token_urlsafe(12)
        generated_confirm = True

    async with async_session() as db:
        from sqlalchemy import select
        existing = await db.execute(select(User).where(User.username == username))
        if existing.scalar_one_or_none():
            print(f"Admin user '{username}' already exists. Skipping creation.")
            return

        user = User(
            account_type="admin",
            username=username,
            password_hash=hash_password(password),
            status="active",
            must_change_password=False
        )
        db.add(user)
        await db.flush()
        
        admin_sec = AdminSecuritySetting(
            user_id=user.id,
            confirmation_password_hash=hash_password(confirm_password)
        )
        db.add(admin_sec)
        await db.commit()
        
        print("="*50)
        print("✅ Initial Admin Created Successfully!")
        print(f"Username: {username}")
        if generated_pwd:
            print(f"Login Password (Randomly Generated): {password}")
        if generated_confirm:
            print(f"Confirmation Password (Randomly Generated): {confirm_password}")
        print("⚠️ PLEASE SAVE THESE CREDENTIALS NOW. THEY WILL NOT BE SHOWN AGAIN.")
        print("="*50)

if __name__ == "__main__":
    asyncio.run(init_admin())
