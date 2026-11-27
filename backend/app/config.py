import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Optional

# Load .env from backend directory
load_dotenv(Path(__file__).parent.parent / ".env")


class Settings:
    DB_SERVER: str = os.getenv("DB_SERVER", r"DIYA\SQLEXPRESS")
    DB_NAME: str = os.getenv("DB_NAME", "FinalProject")
    DB_TRUSTED: str = os.getenv("DB_TRUSTED", "yes")
    DB_USER: Optional[str] = os.getenv("DB_USER")
    DB_PASSWORD: Optional[str] = os.getenv("DB_PASSWORD")

    SECRET_KEY: str = os.getenv("SECRET_KEY", "movewise-secret-change-me")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY") or None
    GOOGLE_MAPS_API_KEY: Optional[str] = os.getenv("GOOGLE_MAPS_API_KEY") or None
    OGD_API_KEY: str = os.getenv("OGD_API_KEY", "579b464db66ec23bdd000001cdd3946e44ce4aad7209ff7b23ac571b")

    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:5173")


settings = Settings()
