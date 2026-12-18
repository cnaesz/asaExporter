"""
پیکربندی اپلیکیشن
تمام متغیرهای محیطی را از .env می‌خواند
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """
    تنظیمات اپلیکیشن
    این کلاس تمام تنظیمات را مدیریت می‌کند
    """
    
    # اطلاعات اپ
    app_name: str = "Ticket Manager"
    debug: bool = False
    
    # دیتابیس
    database_url: str = "sqlite:///./ticket_manager.db"
    
    # احراز هویت (JWT)
    secret_key: str = "your-secret-key-change-this"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # پیامک
    sms_api_key: Optional[str] = None
    sms_enabled: bool = False
    sms_provider: str = "placeholder"  # kavenegar, pagos, etc
    
    # CORS (برای اتصال frontend)
    allowed_origins: list = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
    ]
    
    class Config:
        """
        پایدار: Pydantic می‌خواند که .env فایل اینجا باشد
        """
        env_file = ".env"
        case_sensitive = False


# یک نمونه از تنظیمات برای استفاده در سراسر اپ
settings = Settings()
