"""Download model artifacts into the runtime cache, never into the source tree."""
from __future__ import annotations

from pathlib import Path

from filelock import FileLock

from app.config import settings


def ensure_yolo_checkpoint() -> Path:
    """Return the cached YOLO checkpoint, downloading it from Google Drive once."""
    destination = settings.yolo_weights_path.expanduser()
    if destination.is_file() and destination.stat().st_size > 0:
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(str(destination) + ".lock"):
        if destination.is_file() and destination.stat().st_size > 0:
            return destination

        drive_id = settings.yolo_weights_drive_id.strip()
        if not drive_id:
            raise FileNotFoundError(
                "YOLO checkpoint is not cached and YOLO_WEIGHTS_DRIVE_ID is unset. "
                "Set it to the Google Drive file ID for the shared .pt checkpoint."
            )

        try:
            import gdown
        except ImportError as exc:  # pragma: no cover - dependency installation error
            raise RuntimeError("gdown is required to download the YOLO checkpoint") from exc

        temporary = destination.with_name(destination.name + ".part")
        temporary.unlink(missing_ok=True)
        try:
            downloaded = gdown.download(
                id=drive_id, output=str(temporary), quiet=True, fuzzy=True
            )
            if not downloaded or not temporary.is_file() or temporary.stat().st_size == 0:
                raise RuntimeError(
                    "Google Drive returned no checkpoint; verify the file ID and sharing access."
                )
            temporary.replace(destination)
        except Exception as exc:
            temporary.unlink(missing_ok=True)
            if isinstance(exc, RuntimeError):
                raise
            raise RuntimeError(f"Could not download YOLO checkpoint from Google Drive: {exc}") from exc

    return destination
