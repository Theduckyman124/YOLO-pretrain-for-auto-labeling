"""Dataset upload, ZIP-safe extraction, Pillow validation & SHA-256 deduplication (A3-02)."""
from __future__ import annotations

import hashlib
import io
import uuid
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

from fastapi import HTTPException, UploadFile, status
from PIL import Image as PILImage
from PIL import UnidentifiedImageError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Dataset, Image
from app.services.storage_service import get_dataset_storage_prefix, save_image_bytes

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

DEFAULT_BDD100K_CLASS_MAP: dict[str, str] = {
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


def _safe_zip_member_name(member_name: str) -> str:
    """Reject ZIP path traversal (../, absolute paths, drive letters) — AC01."""
    normalized = member_name.replace("\\", "/")
    posix = PurePosixPath(normalized)
    if posix.is_absolute() or ".." in posix.parts or ":" in normalized:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsafe ZIP path detected (path traversal blocked): {member_name}",
        )
    return normalized


def _is_zip_symlink(info: zipfile.ZipInfo) -> bool:
    """Detect POSIX symlink entries inside a ZIP archive."""
    unix_mode = info.external_attr >> 16
    return (unix_mode & 0o170000) == 0o120000


def _validate_image_bytes(data: bytes) -> tuple[bool, int | None, int | None, str | None]:
    """Validate image bytes using Pillow and return (is_valid, width, height, reason)."""
    if not data:
        return False, None, None, "empty_file"
    try:
        with PILImage.open(io.BytesIO(data)) as img:
            img.verify()
        with PILImage.open(io.BytesIO(data)) as img:
            width, height = img.size
        if width <= 0 or height <= 0:
            return False, None, None, "invalid_dimensions"
        return True, width, height, None
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        return False, None, None, f"corrupt_image: {exc}"


def _next_external_image_id(db: Session, dataset_id: uuid.UUID) -> int:
    current_max = db.scalar(
        select(func.max(Image.external_image_id)).where(Image.dataset_id == dataset_id)
    )
    return 1 if current_max is None else current_max + 1


def _existing_valid_hashes(db: Session, dataset_id: uuid.UUID) -> set[str]:
    rows = db.scalars(
        select(Image.sha256).where(
            Image.dataset_id == dataset_id,
            Image.is_valid.is_(True),
        )
    ).all()
    return set(rows)


async def ingest_uploaded_files(
    db: Session,
    dataset: Dataset,
    files: list[UploadFile],
    source_group: str | None = None,
) -> dict[str, Any]:
    """Ingest uploaded images or ZIP files safely into storage and PostgreSQL."""
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one image or ZIP file is required.",
        )

    if not dataset.storage_path:
        dataset.storage_path = get_dataset_storage_prefix(dataset.id)

    candidates: list[tuple[str, bytes]] = []
    for upload in files:
        raw = await upload.read()
        orig_name = Path(upload.filename or "unnamed").name
        ext = Path(orig_name).suffix.lower()

        if ext == ".zip":
            try:
                zf = zipfile.ZipFile(io.BytesIO(raw))
            except zipfile.BadZipFile as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid ZIP archive '{orig_name}': {exc}",
                ) from exc

            with zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    safe_rel = _safe_zip_member_name(info.filename)
                    if _is_zip_symlink(info):
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Symlink entry blocked in ZIP: {info.filename}",
                        )
                    member_name = Path(safe_rel).name
                    if member_name.startswith(".") or "__MACOSX" in safe_rel:
                        continue
                    candidates.append((member_name, zf.read(info)))
        else:
            candidates.append((orig_name, raw))

    next_ext_id = _next_external_image_id(db, dataset.id)
    seen_hashes = _existing_valid_hashes(db, dataset.id)

    added_valid = 0
    added_corrupt = 0
    added_duplicates = 0
    corrupt_details: list[dict[str, str]] = []
    duplicate_details: list[dict[str, str]] = []
    created_images: list[Image] = []

    for filename, data in candidates:
        ext = Path(filename).suffix.lower()
        sha256 = hashlib.sha256(data).hexdigest()

        if ext not in ALLOWED_IMAGE_EXTS:
            added_corrupt += 1
            reason = f"unsupported_extension: {ext or 'none'}"
            corrupt_details.append({"filename": filename, "reason": reason})
            img = Image(
                dataset_id=dataset.id,
                external_image_id=next_ext_id,
                filename=filename,
                file_path="",
                sha256=sha256,
                file_size_bytes=len(data),
                source_group=source_group,
                split=dataset.split,
                is_valid=False,
                invalid_reason=reason,
                status="FAILED",
            )
            next_ext_id += 1
            db.add(img)
            created_images.append(img)
            continue

        if sha256 in seen_hashes:
            added_duplicates += 1
            duplicate_details.append({"filename": filename, "sha256": sha256})
            continue

        is_valid, width, height, invalid_reason = _validate_image_bytes(data)
        if not is_valid:
            added_corrupt += 1
            corrupt_details.append(
                {"filename": filename, "reason": invalid_reason or "corrupt_image"}
            )
            img = Image(
                dataset_id=dataset.id,
                external_image_id=next_ext_id,
                filename=filename,
                file_path="",
                sha256=sha256,
                file_size_bytes=len(data),
                source_group=source_group,
                split=dataset.split,
                is_valid=False,
                invalid_reason=invalid_reason,
                status="FAILED",
            )
            next_ext_id += 1
            db.add(img)
            created_images.append(img)
            continue

        stored_name = f"{next_ext_id:06d}_{Path(filename).name}"
        try:
            stored_uri, storage_prefix = save_image_bytes(
                dataset_id=dataset.id,
                stored_name=stored_name,
                data=data,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Object storage upload failed: {exc}",
            ) from exc

        if not dataset.storage_path:
            dataset.storage_path = storage_prefix

        seen_hashes.add(sha256)
        added_valid += 1
        img = Image(
            dataset_id=dataset.id,
            external_image_id=next_ext_id,
            filename=filename,
            file_path=stored_uri,
            sha256=sha256,
            width=width,
            height=height,
            file_size_bytes=len(data),
            source_group=source_group,
            split=dataset.split,
            is_valid=True,
            status="VALIDATED",
        )
        next_ext_id += 1
        db.add(img)
        created_images.append(img)

    dataset.total_files += len(candidates)
    dataset.valid_images += added_valid
    dataset.corrupt_files += added_corrupt
    dataset.duplicate_files += added_duplicates

    report = dict(dataset.validation_report or {})
    report["corrupt_files"] = list(report.get("corrupt_files", [])) + corrupt_details
    report["duplicate_files"] = list(report.get("duplicate_files", [])) + duplicate_details
    dataset.validation_report = report

    db.commit()
    db.refresh(dataset)

    return {
        "dataset_id": str(dataset.id),
        "uploaded_files": len(candidates),
        "valid_images_added": added_valid,
        "corrupt_files_added": added_corrupt,
        "duplicate_files_skipped": added_duplicates,
        "dataset_totals": {
            "total_files": dataset.total_files,
            "valid_images": dataset.valid_images,
            "corrupt_files": dataset.corrupt_files,
            "duplicate_files": dataset.duplicate_files,
        },
        "corrupt_details": corrupt_details,
        "duplicate_details": duplicate_details,
    }
