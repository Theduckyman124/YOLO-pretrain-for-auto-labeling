"""Object storage abstraction supporting MinIO (S3-compatible) and local filesystem.

Objects stored in MinIO use the URI format ``minio://<bucket>/<object_key>`` in
``images.file_path`` so existing local filesystem paths continue to work seamlessly.
"""
from __future__ import annotations

import io
import mimetypes
import tempfile
import threading
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from minio import Minio
from minio.error import S3Error

from app.config import settings

MINIO_URI_PREFIX = "minio://"

_CLIENT_LOCK = threading.Lock()
_MINIO_CLIENT: Minio | None = None
_ENSURED_BUCKETS: set[str] = set()


def is_minio_uri(file_path: str | None) -> bool:
    return bool(file_path and file_path.startswith(MINIO_URI_PREFIX))


def parse_minio_uri(uri: str) -> tuple[str, str]:
    """Split ``minio://bucket/path/to/obj`` into ``(bucket, object_key)``."""
    without_scheme = uri[len(MINIO_URI_PREFIX) :]
    bucket, sep, object_key = without_scheme.partition("/")
    if not bucket or not sep or not object_key:
        raise ValueError(f"Malformed MinIO URI: {uri}")
    return bucket, object_key


def _guess_content_type(filename: str) -> str:
    guessed, _ = mimetypes.guess_type(filename)
    return guessed or "application/octet-stream"


def get_minio_client() -> Minio:
    global _MINIO_CLIENT
    with _CLIENT_LOCK:
        if _MINIO_CLIENT is None:
            _MINIO_CLIENT = Minio(
                endpoint=settings.minio_endpoint,
                access_key=settings.minio_access_key,
                secret_key=settings.minio_secret_key,
                secure=settings.minio_secure,
            )
        return _MINIO_CLIENT


def ensure_minio_bucket(bucket: str | None = None) -> str:
    target_bucket = bucket or settings.minio_bucket
    with _CLIENT_LOCK:
        if target_bucket in _ENSURED_BUCKETS:
            return target_bucket
    client = get_minio_client()
    if not client.bucket_exists(target_bucket):
        client.make_bucket(target_bucket)
    with _CLIENT_LOCK:
        _ENSURED_BUCKETS.add(target_bucket)
    return target_bucket


def get_dataset_storage_prefix(dataset_id: uuid.UUID) -> str:
    if settings.storage_backend == "minio":
        return f"{MINIO_URI_PREFIX}{settings.minio_bucket}/datasets/{dataset_id}"
    dataset_dir = (settings.storage_dir / "datasets" / str(dataset_id)).resolve()
    dataset_dir.mkdir(parents=True, exist_ok=True)
    return str(dataset_dir)


def save_image_bytes(
    dataset_id: uuid.UUID,
    stored_name: str,
    data: bytes,
) -> tuple[str, str]:
    """Persist validated image bytes to MinIO or local storage.

    Returns ``(image_file_path_or_uri, dataset_storage_prefix)``.
    """
    safe_name = Path(stored_name).name
    if settings.storage_backend == "minio":
        bucket = ensure_minio_bucket()
        object_key = f"datasets/{dataset_id}/{safe_name}"
        client = get_minio_client()
        client.put_object(
            bucket_name=bucket,
            object_name=object_key,
            data=io.BytesIO(data),
            length=len(data),
            content_type=_guess_content_type(safe_name),
        )
        return (
            f"{MINIO_URI_PREFIX}{bucket}/{object_key}",
            f"{MINIO_URI_PREFIX}{bucket}/datasets/{dataset_id}",
        )

    dataset_dir = (settings.storage_dir / "datasets" / str(dataset_id)).resolve()
    dataset_dir.mkdir(parents=True, exist_ok=True)
    dest_path = (dataset_dir / safe_name).resolve()
    if dataset_dir not in dest_path.parents:
        raise ValueError(f"Invalid destination path for filename: {stored_name}")
    dest_path.write_bytes(data)
    return str(dest_path), str(dataset_dir)


def read_image_bytes(file_path: str, filename: str) -> tuple[bytes, str]:
    """Read raw image bytes and MIME type from MinIO or local filesystem."""
    if is_minio_uri(file_path):
        bucket, object_key = parse_minio_uri(file_path)
        client = get_minio_client()
        resp = None
        try:
            resp = client.get_object(bucket, object_key)
            data = resp.read()
            content_type = resp.headers.get("Content-Type") or _guess_content_type(filename)
            return data, content_type
        except S3Error as exc:
            raise FileNotFoundError(
                f"MinIO object not found ({file_path}): {exc.code}"
            ) from exc
        finally:
            if resp is not None:
                resp.close()
                resp.release_conn()

    local_path = Path(file_path)
    if not file_path or not local_path.is_file():
        raise FileNotFoundError(f"Local image file not found: {file_path}")
    return local_path.read_bytes(), _guess_content_type(filename)


@contextmanager
def materialize_local_image(file_path: str, filename: str) -> Iterator[Path]:
    """Provide a real local file Path for ai_engine (auto-cleans temp files for MinIO)."""
    if is_minio_uri(file_path):
        data, _ = read_image_bytes(file_path, filename)
        safe_name = Path(filename or "image.jpg").name
        with tempfile.TemporaryDirectory(prefix="m24_minio_") as tmp_dir:
            tmp_path = Path(tmp_dir) / safe_name
            tmp_path.write_bytes(data)
            yield tmp_path
        return

    local_path = Path(file_path)
    if not file_path or not local_path.is_file():
        raise FileNotFoundError(f"Image file missing or invalid: {file_path}")
    yield local_path


def check_storage_health() -> tuple[bool, str | None]:
    """Verify configured storage backend connectivity for GET /health."""
    if settings.storage_backend != "minio":
        try:
            settings.storage_dir.mkdir(parents=True, exist_ok=True)
            return True, f"local:{settings.storage_dir}"
        except Exception as exc:  # pragma: no cover
            return False, str(exc)

    try:
        bucket = ensure_minio_bucket()
        return True, f"minio://{settings.minio_endpoint}/{bucket}"
    except Exception as exc:  # pragma: no cover
        return False, str(exc)
