import asyncio
import os
import secrets
import argparse
from app.core.security import hash_password

async def init_admin():
    parser = argparse.ArgumentParser(description="Initialize or reset an admin account.")
    parser.add_argument("--reset", action="store_true", help="Reset password if user already exists")
    args = parser.parse_args()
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
        result = await db.execute(select(User).where(User.username == username))
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            if not args.reset:
                print(f"Admin user '{username}' already exists. Use --reset to change password. Skipping.")
                return
            
            print(f"User '{username}' exists. Resetting password...")
            existing_user.password_hash = hash_password(password)
            existing_user.status = "active"
            existing_user.must_change_password = False
            
            # 同时也需要更新安全设置表中的确认密码
            sec_result = await db.execute(select(AdminSecuritySetting).where(AdminSecuritySetting.user_id == existing_user.id))
            admin_sec = sec_result.scalar_one_or_none()
            if admin_sec:
                admin_sec.confirmation_password_hash = hash_password(confirm_password)
            else:
                admin_sec = AdminSecuritySetting(
                    user_id=existing_user.id,
                    confirmation_password_hash=hash_password(confirm_password)
                )
                db.add(admin_sec)
                
            await db.commit()
            print(f"✅ User '{username}' password has been reset!")
        else:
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
            print(f"✅ Initial Admin Created Successfully!")
        print(f"Username: {username}")
        if generated_pwd:
            print(f"Login Password (Randomly Generated): {password}")
        if generated_confirm:
            print(f"Confirmation Password (Randomly Generated): {confirm_password}")
        print("⚠️ PLEASE SAVE THESE CREDENTIALS NOW. THEY WILL NOT BE SHOWN AGAIN.")
        print("="*50)
        
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(init_admin())
