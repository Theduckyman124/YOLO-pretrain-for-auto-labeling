"""Application configuration loaded from backend/.env."""
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "M24 Self-Correcting Annotation Backend"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"

    database_url: str = Field(
        default="postgresql+psycopg://m24_user:m24_pass@localhost:5432/m24_db",
        description="SQLAlchemy PostgreSQL connection URL.",
    )
    db_echo: bool = False
    db_pool_size: int = 10
    db_max_overflow: int = 20

    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:3000,http://127.0.0.1:3000"
    )
    storage_backend: str = Field(
        default="minio",
        description="Image storage backend: 'minio' (S3 object storage) or 'local'.",
    )
    storage_dir: Path = BACKEND_ROOT / "storage"

    # MinIO Object Storage settings (S3-compatible)
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin123"
    minio_bucket: str = "m24-images"
    minio_secure: bool = False

    # Model artifacts are stored in a runtime cache, never in the source tree.
    yolo_weights_path: Path = Path.home() / ".cache" / "m24" / "yolo" / "best-ver3.pt"
    yolo_weights_drive_id: str = ""
    yolo_device: str = "auto"
    yolo_conf: float = 0.35
    yolo_iou: float = 0.7
    yolo_imgsz: int = 640
    dino_model_id: str = "IDEA-Research/grounding-dino-tiny"
    dino_device: str = "cpu"
    sahi_device: str = "auto"
    tool_timeout_sec: float = 45.0

    default_max_actions: int = 1
    default_budget_ms: int = 50000
    default_audit_seed: int = 42
    default_audit_ratio: float = 0.05

    @model_validator(mode="after")
    def resolve_storage_dir(self) -> "Settings":
        if not self.storage_dir.is_absolute():
            self.storage_dir = (BACKEND_ROOT / self.storage_dir).resolve()
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
