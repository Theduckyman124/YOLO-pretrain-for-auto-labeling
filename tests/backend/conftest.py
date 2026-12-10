"""Shared PostgreSQL 16 pytest fixtures for M24 v2 Active Learning backend & E2E tests."""
from __future__ import annotations

import hashlib
import os
import sys
import uuid
from collections.abc import Generator
from pathlib import Path
from typing import Any

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

DEFAULT_TEST_DB_NAME = "m24_test_al"
DEFAULT_PG_USER = os.getenv("TEST_PG_USER", "m24_user")
DEFAULT_PG_PASS = os.getenv("TEST_PG_PASS", "m24_pass")
DEFAULT_PG_HOST = os.getenv("TEST_PG_HOST", "localhost")
DEFAULT_PG_PORT = os.getenv("TEST_PG_PORT", "5432")
DEFAULT_ADMIN_DB = os.getenv("TEST_PG_ADMIN_DB", "m24_db")

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    f"postgresql+psycopg://{DEFAULT_PG_USER}:{DEFAULT_PG_PASS}@{DEFAULT_PG_HOST}:{DEFAULT_PG_PORT}/{DEFAULT_TEST_DB_NAME}",
)
ADMIN_PSYCOPG_DSN = (
    f"postgresql://{DEFAULT_PG_USER}:{DEFAULT_PG_PASS}@{DEFAULT_PG_HOST}:{DEFAULT_PG_PORT}/{DEFAULT_ADMIN_DB}"
)

BDD100K_CLASS_MAP: dict[str, str] = {
    "0": "bike",
    "1": "bus",
    "2": "car",
    "3": "motor",
    "4": "person",
    "5": "rider",
    "6": "traffic light",
    "7": "traffic sign",
    "8": "train",
    "9": "truck",
}


def make_alembic_config(db_url: str = TEST_DATABASE_URL) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    cfg.attributes["sqlalchemy.url"] = db_url
    return cfg


def _ensure_test_database_exists() -> None:
    try:
        conn = psycopg.connect(ADMIN_PSYCOPG_DSN, autocommit=True, connect_timeout=4)
    except Exception as exc:
        pytest.skip(f"PostgreSQL 16 test server unavailable ({exc})")
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DEFAULT_TEST_DB_NAME,))
            if cur.fetchone() is None:
                cur.execute(f'CREATE DATABASE "{DEFAULT_TEST_DB_NAME}"')
    finally:
        conn.close()


@pytest.fixture(scope="session")
def pg_engine():
    """Provision dedicated PostgreSQL 16 test DB and run Alembic migrations up to head."""
    _ensure_test_database_exists()
    os.environ["DATABASE_URL"] = TEST_DATABASE_URL
    cfg = make_alembic_config(TEST_DATABASE_URL)
    command.upgrade(cfg, "head")
    engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(pg_engine) -> Generator[Session, None, None]:
    """Provide a clean PostgreSQL 16 session with tables reset between tests."""
    SessionTesting = sessionmaker(bind=pg_engine, autocommit=False, autoflush=False)
    session = SessionTesting()
    # TRUNCATE resets data cleanly without firing row-level v0 DELETE triggers
    session.execute(
        text(
            """
            TRUNCATE TABLE
                critic_activation_logs,
                critic_feedbacks,
                learning_round_selections,
                learning_rounds,
                critic_scores,
                review_events,
                action_events,
                boxes,
                annotation_versions,
                job_items,
                jobs,
                images,
                datasets,
                benchmarks
            RESTART IDENTITY CASCADE;
            DELETE FROM critic_versions WHERE version_id <> 'heuristic_v0';
            UPDATE critic_versions SET is_active = TRUE WHERE version_id = 'heuristic_v0';
            """
        )
    )
    session.commit()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture()
def api_client(pg_engine, db_session: Session, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    from app import config as config_mod
    from app.db import session as db_session_mod
    from app.db.session import get_db
    from app.main import app
    from app.services import al_round_service, al_train_service

    TestSessionLocal = sessionmaker(bind=pg_engine, autocommit=False, autoflush=False)
    monkeypatch.setattr(db_session_mod, "engine", pg_engine)
    monkeypatch.setattr(config_mod.settings, "storage_backend", "local")
    monkeypatch.setattr(al_round_service, "SessionLocal", TestSessionLocal)
    monkeypatch.setattr(al_train_service, "SessionLocal", TestSessionLocal)

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def seed_dataset_with_v0_images(
    db: Session,
    *,
    name: str = "al_test_ds",
    dataset_split: str = "train",
    image_specs: list[dict[str, Any]],
) -> tuple[Any, list[tuple[Any, Any]]]:
    """Seed a Dataset, valid Images, and immutable v0 AnnotationVersions with boxes."""
    from app.db.models import AnnotationVersion, Box, Dataset, Image

    ds = Dataset(
        name=name,
        description="AL PostgreSQL test dataset",
        split=dataset_split,
        class_map=BDD100K_CLASS_MAP,
        total_files=len(image_specs),
        valid_images=len(image_specs),
    )
    db.add(ds)
    db.flush()

    created: list[tuple[Image, AnnotationVersion]] = []
    for idx, spec in enumerate(image_specs, start=1):
        fname = spec.get("filename", f"img_{idx:04d}.jpg")
        sha = hashlib.sha256(f"{ds.id}:{idx}:{fname}".encode()).hexdigest()
        img = Image(
            dataset_id=ds.id,
            external_image_id=idx,
            filename=fname,
            file_path=f"local://test/{fname}",
            sha256=sha,
            width=spec.get("width", 1280),
            height=spec.get("height", 720),
            file_size_bytes=10240,
            source_group=spec.get("source_group", f"group_{idx % 5}"),
            split=spec.get("split", "train"),
            is_valid=True,
            status=spec.get("status", "PROVISIONAL"),
            risk_bucket=spec.get("risk_bucket", "LOW_RISK"),
        )
        db.add(img)
        db.flush()

        v0 = AnnotationVersion(
            image_id=img.id,
            version_number=0,
            version_tag="v0",
            status="PROVISIONAL",
            source="yolo_baseline",
            model_version="best-mvp.pt",
            is_baseline=True,
        )
        v0.boxes = [
            Box(
                class_id=b["class_id"],
                class_name=b.get("class_name", BDD100K_CLASS_MAP.get(str(b["class_id"]), "car")),
                x1=float(b["x1"]),
                y1=float(b["y1"]),
                x2=float(b["x2"]),
                y2=float(b["y2"]),
                confidence=b.get("confidence", 0.85),
                provenance="yolo_baseline",
            )
            for b in spec.get("boxes", [])
        ]
        db.add(v0)
        db.flush()
        created.append((img, v0))

    db.commit()
    return ds, created
