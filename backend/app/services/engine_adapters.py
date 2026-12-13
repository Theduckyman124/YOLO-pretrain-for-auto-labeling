"""Adapters calling agent-1's ai_engine safely from Backend (A3-03 / A3-04).

Strictly read-only bridge into ``ai_engine`` (never mutates ai_engine files).
Normalizes outputs to PostgreSQL constraints and enforces truthful fallback on
missing dependencies, timeout, or CUDA OOM (R02, AC11).
"""
from __future__ import annotations

import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeoutError
from pathlib import Path
from typing import Any

from PIL import Image as PILImage

from app.config import REPO_ROOT, settings

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_engine.critic.critic import critique  # noqa: E402
from ai_engine.detection.yolo_detector import YOLODetector  # noqa: E402
from ai_engine.merge.merge_diff import merge_and_diff  # noqa: E402
from ai_engine.repair.dino_adapter import GroundingDINOAdapter  # noqa: E402
from ai_engine.repair.sahi_adapter import SAHIAdapter  # noqa: E402

_DETECTOR_LOCK = threading.Lock()
_DETECTOR_CACHE: dict[tuple[str, str], YOLODetector] = {}
_TOOL_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="m24-ai-tool")

PROVENANCE_MAP: dict[str, str] = {
    "yolo_baseline": "yolo_baseline",
    "sahi": "sahi",
    "dino": "dino",
    "grounding_dino": "dino",
    "repair": "merged",
    "merged": "merged",
    "cvat_import": "cvat_import",
    "human": "human",
    "ground_truth": "ground_truth",
}


def normalize_provenance(raw: str | None, fallback: str = "merged") -> str:
    if not raw:
        return fallback
    return PROVENANCE_MAP.get(raw.lower(), fallback)


def resolve_weights_path(model_version: str | None = None) -> Path:
    """Resolve YOLO weights path; defaults to settings.yolo_weights_path (best-ver3.pt)."""
    if model_version:
        candidate = Path(model_version)
        if candidate.is_file():
            return candidate
        repo_candidate = REPO_ROOT / model_version
        if repo_candidate.is_file():
            return repo_candidate
    return settings.yolo_weights_path


def _release_cuda_cache() -> None:
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:  # pragma: no cover - optional torch/cuda
        pass


def _sanitize_class_map(class_map: dict[str, Any] | None) -> dict[str, str]:
    """Keep only numeric class_id keys so YOLODetector never crashes on bad keys."""
    if not class_map:
        return {}
    return {
        str(k): str(v)
        for k, v in class_map.items()
        if str(k).isdigit() and v is not None and str(v).strip()
    }


def get_yolo_detector(
    class_map: dict[str, Any] | None = None,
    model_version: str | None = None,
) -> YOLODetector:
    """Return a cached YOLODetector instance to avoid reloading weights per image."""
    weights_path = resolve_weights_path(model_version)
    clean_map = _sanitize_class_map(class_map)
    map_key = json.dumps(clean_map, sort_keys=True)
    cache_key = (str(weights_path.resolve()), map_key)

    with _DETECTOR_LOCK:
        detector = _DETECTOR_CACHE.get(cache_key)
        if detector is None:
            detector = YOLODetector(
                weights=weights_path,
                class_map=clean_map or None,
                device=settings.yolo_device,
                conf=settings.yolo_conf,
                iou=settings.yolo_iou,
                imgsz=settings.yolo_imgsz,
            )
            _DETECTOR_CACHE[cache_key] = detector
        return detector


def run_yolo_detection(
    image_path: str | Path,
    class_map: dict[str, Any] | None = None,
    model_version: str | None = None,
) -> dict[str, Any]:
    """Run real YOLO inference generating baseline v0 boxes."""
    detector = get_yolo_detector(class_map=class_map, model_version=model_version)
    try:
        return detector.predict(image_path)
    except RuntimeError as exc:
        if "out of memory" in str(exc).lower():
            _release_cuda_cache()
        raise


def run_critic(
    boxes: list[dict[str, Any]],
    image_width: int,
    image_height: int,
    image_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run agent-1's 4-bucket Critic (SMALL_DENSE/MISSING_SUSPECTED/AMBIGUOUS/LOW_RISK)."""
    rgb_img = None
    try:
        if image_path and Path(image_path).is_file():
            with PILImage.open(image_path) as img:
                rgb_img = img.convert("RGB")
        return critique(
            boxes=boxes,
            image_width=image_width,
            image_height=image_height,
            image_rgb=rgb_img,
        )
    finally:
        if rgb_img is not None:
            rgb_img.close()


def _resolve_device_str(configured: str) -> str:
    if configured and configured != "auto":
        return configured
    try:
        import torch

        if torch.cuda.is_available():
            return "cuda:0"
    except Exception:
        pass
    return "cpu"


def _match_class_id(
    raw_cid: Any,
    raw_name: Any,
    class_map: dict[str, Any],
) -> tuple[int, str] | None:
    """Map repair tool box label cleanly into dataset class_map."""
    clean_map = _sanitize_class_map(class_map)
    try:
        cid_int = int(raw_cid)
    except (TypeError, ValueError):
        cid_int = -1

    if cid_int >= 0 and str(cid_int) in clean_map:
        return cid_int, clean_map[str(cid_int)]

    label_norm = str(raw_name or "").strip().lower().rstrip(".")
    if not label_norm:
        return None

    # Exact case-insensitive name match
    for k, v in clean_map.items():
        if v.strip().lower() == label_norm:
            return int(k), v

    # Fallback substring match (Grounding DINO occasionally concatenates nearby prompt tokens)
    for k, v in clean_map.items():
        v_norm = v.strip().lower()
        if v_norm in label_norm or label_norm in v_norm:
            return int(k), v

    return None


def run_repair_tool(
    tool: str,
    image_path: str | Path,
    class_map: dict[str, Any],
    *,
    model_version: str | None = None,
    timeout_sec: float | None = None,
) -> dict[str, Any]:
    """Execute SAHI or Grounding DINO repair adapter with timeout & OOM isolation."""
    started = time.perf_counter()
    effective_timeout = timeout_sec if timeout_sec is not None else settings.tool_timeout_sec
    sahi_device = _resolve_device_str(settings.sahi_device)
    dino_device = _resolve_device_str(settings.dino_device)

    def _invoke() -> dict[str, Any]:
        if tool == "SAHI":
            weights_path = resolve_weights_path(model_version)
            adapter = SAHIAdapter(
                weights=weights_path,
                confidence=settings.yolo_conf,
                device=sahi_device,
            )
            return adapter.predict(image_path)
        if tool == "DINO":
            clean_map = _sanitize_class_map(class_map)
            prompts = [
                clean_map[k]
                for k in sorted(clean_map.keys(), key=int)
            ]
            dino_path = settings.dino_model_path or "__missing_dino_model_path__"
            adapter = GroundingDINOAdapter(
                model_path=dino_path,
                class_prompts=prompts,
                device=dino_device,
            )
            return adapter.predict(image_path)
        return {
            "status": "unavailable",
            "boxes": [],
            "error_reason": f"Unsupported repair tool: {tool}",
            "latency_ms": 0.0,
        }

    future = _TOOL_EXECUTOR.submit(_invoke)
    try:
        result = future.result(timeout=effective_timeout)
    except FuturesTimeoutError:
        future.cancel()
        return {
            "status": "timeout",
            "boxes": [],
            "error_reason": f"{tool} timed out after {effective_timeout:.1f}s",
            "latency_ms": (time.perf_counter() - started) * 1000.0,
        }
    except Exception as exc:
        err_msg = f"{type(exc).__name__}: {exc}"
        is_oom = "out of memory" in err_msg.lower()
        if is_oom:
            _release_cuda_cache()
        return {
            "status": "oom" if is_oom else "error",
            "boxes": [],
            "error_reason": err_msg,
            "latency_ms": (time.perf_counter() - started) * 1000.0,
        }

    raw_status = str(result.get("status", "error")).lower()
    err_reason = str(result.get("error_reason", ""))
    if raw_status != "ok" and "out of memory" in err_reason.lower():
        _release_cuda_cache()
        result["status"] = "oom"

    # Normalize box provenance & map labels cleanly to dataset class_map
    if result.get("status") == "ok":
        valid_boxes: list[dict[str, Any]] = []
        default_prov = "sahi" if tool == "SAHI" else "dino"
        for b in result.get("boxes", []):
            mapped = _match_class_id(b.get("class_id"), b.get("class_name"), class_map)
            xyxy = b.get("xyxy")
            if mapped is None or not xyxy or len(xyxy) != 4:
                continue
            cid, cname = mapped
            x1, y1, x2, y2 = [float(v) for v in xyxy]
            x1, y1 = max(0.0, x1), max(0.0, y1)
            if x2 <= x1 or y2 <= y1:
                continue
            valid_boxes.append(
                {
                    "xyxy": [x1, y1, x2, y2],
                    "class_id": cid,
                    "class_name": cname,
                    "confidence": b.get("confidence"),
                    "provenance": normalize_provenance(b.get("provenance"), default_prov),
                }
            )
        result["boxes"] = valid_boxes
    return result


def run_merge_and_diff(
    baseline_boxes: list[dict[str, Any]],
    repair_boxes: list[dict[str, Any]],
    *,
    iou_threshold: float = 0.55,
) -> dict[str, Any]:
    """Merge baseline v0 with additional repair boxes without mutating v0 (AC06)."""
    return merge_and_diff(
        baseline=baseline_boxes,
        additional=repair_boxes,
        iou_threshold=iou_threshold,
    )
