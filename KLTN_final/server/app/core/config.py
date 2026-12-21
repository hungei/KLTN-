import os
import secrets
import warnings
from pathlib import Path
from dotenv import load_dotenv

# Tìm và nạp .env từ server hoặc root KLTN_final
for env_path in [
    Path(__file__).resolve().parent.parent.parent / ".env",
    Path(__file__).resolve().parent.parent.parent.parent / ".env",
]:
    if env_path.exists():
        load_dotenv(dotenv_path=env_path)
        break

from pydantic import BaseModel


def _split_env(value: str | None) -> list[str]:
    if not value:
        return [
            "http://localhost:5173",
            "http://103.161.17.60",
            "https://103.161.17.60",
            "http://aibuild.ap.vn",
            "https://aibuild.ap.vn",
            "http://www.aibuild.ap.vn",
            "https://www.aibuild.ap.vn",
        ]
    return [item.strip() for item in value.split(",") if item.strip()]


def _load_secret_env(name: str) -> str:
    val = (os.getenv(name) or "").strip()
    if val:
        return val
    warnings.warn(
        f"[Security] Environment variable '{name}' is not set. Using an ephemeral 32-byte random secret for this process.",
        RuntimeWarning,
    )
    return secrets.token_urlsafe(32)


class Settings(BaseModel):
    postgres_url: str = os.getenv(
        "POSTGRES_URL", "postgresql+asyncpg://techshop:techshop@postgres:5432/techshop"
    )
    mongo_url: str = os.getenv("MONGO_URL", "mongodb://mongo:27017/techshop")
    jwt_secret: str = _load_secret_env("JWT_SECRET")
    llm_provider: str = os.getenv("LLM_PROVIDER", "local")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    cors_origins: list[str] = _split_env(os.getenv("CORS_ORIGINS"))
    ai_advisor_url: str = os.getenv("AI_ADVISOR_URL", "http://127.0.0.1:8000")
    internal_sync_token: str = os.getenv("INTERNAL_SYNC_TOKEN", "")
    
    # Cấu hình SMTP gửi Email (Đơn hàng & Khuyến mãi)
    smtp_server: str = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_user: str | None = os.getenv("SMTP_USER")
    smtp_password: str | None = os.getenv("SMTP_PASSWORD")
    store_name: str = os.getenv("STORE_NAME", "AI Build")

    # SePay Payment Integration Configuration (Backend-only secrets, loaded strictly from .env)
    sepay_mode: str = os.getenv("SEPAY_MODE", "sandbox")
    sepay_webhook_secret: str = _load_secret_env("SEPAY_WEBHOOK_SECRET")
    sepay_api_token: str = os.getenv("SEPAY_API_TOKEN", "")
    sepay_auth_method: str = os.getenv("SEPAY_AUTH_METHOD", "hmac_sha256")  # hmac_sha256 | apikey | both
    sepay_bank_code: str = os.getenv("SEPAY_BANK_CODE", "MBBank")
    sepay_bank_full_name: str = os.getenv("SEPAY_BANK_FULL_NAME", "Ngân hàng TMCP Quân đội (MB Bank)")
    sepay_bank_account: str = os.getenv("SEPAY_BANK_ACCOUNT", "")
    sepay_account_name: str = os.getenv("SEPAY_ACCOUNT_NAME", "")
    sepay_payment_prefix: str = os.getenv("SEPAY_PAYMENT_PREFIX", "DH")
    sepay_qr_image_url: str = os.getenv("SEPAY_QR_IMAGE_URL", "/sepay-bank-qr.png")
    sepay_api_base_url: str = os.getenv("SEPAY_API_BASE_URL", "https://userapi.sepay.vn/v2")
    sepay_webhook_tolerance_seconds: int = int(os.getenv("SEPAY_WEBHOOK_TOLERANCE_SECONDS", "300"))


settings = Settings()
