from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULTS = {
    "secret_key": "change-me-in-production",
    "admin_secret_key": "admin-secret-change-me",
    "superadmin_password": "change-me-now",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./engrow.db"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30
    reset_token_expire_minutes: int = 60

    frontend_origin: str = "http://localhost:3000"

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    from_email: str = "noreply@engrow.app"

    backup_dir: str = "./backups"
    backup_interval_hours: int = 6

    superadmin_email: str = "admin@engrow.app"
    superadmin_password: str = "change-me-now"
    admin_secret_key: str = "admin-secret-change-me"

    google_client_id: str = ""

    vapid_private_key_path: str = "./vapid_private_key.pem"
    vapid_public_key: str = ""
    vapid_admin_email: str = "admin@engrow.app"

    enable_docs: bool = False

    @model_validator(mode="after")
    def reject_insecure_defaults(self):
        """Refuse to start while a secret still holds its documented placeholder value."""
        unsafe = [name for name, value in INSECURE_DEFAULTS.items() if getattr(self, name) == value]
        if unsafe:
            raise ValueError(f"Insecure default value for: {', '.join(unsafe).upper()}. Set them in the environment.")
        return self


settings = Settings()
