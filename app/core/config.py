"""
Application configuration
"""
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "Task Management API"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = "sqlite:///./task_management.db"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production-please-use-environment-variables"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    CORS_ORIGINS: List[str] = ["*"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

