"""6-step M24 State Machine per-image pipeline (A3-03 / A3-04).

State flow:
  CREATED -> VALIDATED -> DETECTING -> CRITIQUING -> ROUTING -> REPAIRING
          -> PROVISIONAL / REVIEW_REQUIRED (-> VERIFIED via human/CVAT review)
          (exceptions isolated per-image -> FAILED / CANCELLED)
"""
from __future__ import annotations

import logging
import time
import uuid
from contextlib import ExitStack
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    ActionEvent,
    AnnotationVersion,
    Box,
    Dataset,
    Image,
    Job,
    JobItem,
)
from app.repositories.annotation_repo import AnnotationRepository
from app.repositories.memory_repo import MemoryRepository
from app.services.engine_adapters import (
    normalize_provenance,
    run_critic,
    run_merge_and_diff,
    run_repair_tool,
    run_yolo_detection,
)
from app.services.orchestrator import choose_next_action, should_audit_low_risk
from app.services.storage_service import materialize_local_image

logger = logging.getLogger(__name__)


def _next_step_index(db: Session, image_id: uuid.UUID) -> int:
    current = db.scalar(
        select(func.max(ActionEvent.step_index)).where(ActionEvent.image_id == image_id)
    )
    return 0 if current is None else current + 1


def _record_event(
    db: Session,
    *,
    job_id: uuid.UUID,
    image_id: uuid.UUID,
    step_index: int,
    state: str,
    action: str,
    reason: str,
    risk_bucket: str | None = None,
    tool_status: str = "ok",
    utility_score: float | None = None,
    latency_ms: int = 0,
    input_version_id: uuid.UUID | None = None,
    output_version_id: uuid.UUID | None = None,
    payload: dict[str, Any] | None = None,
) -> ActionEvent:
    ev = ActionEvent(
        job_id=job_id,
        image_id=image_id,
        step_index=step_index,
        state=state,
        risk_bucket=risk_bucket,
        action=action,
        tool_status=tool_status,
        utility_score=utility_score,
        reason=reason,
        latency_ms=max(0, int(latency_ms)),
        input_version_id=input_version_id,
        output_version_id=output_version_id,
        payload=payload or {},
    )
    db.add(ev)
    return ev


def _version_boxes_as_dicts(version: AnnotationVersion) -> list[dict[str, Any]]:
    return [
        {
            "xyxy": [b.x1, b.y1, b.x2, b.y2],
            "class_id": b.class_id,
            "class_name": b.class_name,
            "confidence": b.confidence,
            "provenance": b.provenance,
        }
        for b in version.boxes
    ]


def _get_existing_baseline_v0(db: Session, image_id: uuid.UUID) -> AnnotationVersion | None:
    stmt = (
        select(AnnotationVersion)
        .options(selectinload(AnnotationVersion.boxes))
        .where(
            AnnotationVersion.image_id == image_id,
            AnnotationVersion.version_number == 0,
        )
    )
    return db.scalars(stmt).first()


def process_single_job_item(
    db: Session,
    job: Job,
    dataset: Dataset,
    item: JobItem,
    image: Image,
) -> bool:
    """Execute the 6-step M24 AI pipeline on one image with isolated error handling.

    Returns True if the image completed cleanly, False if it failed.
    """
    item.started_at = datetime.now(UTC)
    item.error_message = None
    step_idx = _next_step_index(db, image.id)

    stack = ExitStack()
    try:
        if not image.is_valid or not image.file_path:
            raise FileNotFoundError(f"Image file missing or invalid: {image.file_path}")
        img_path = stack.enter_context(
            materialize_local_image(image.file_path, image.filename)
        )

        # ------------------------------------------------------------------
        # STEP 2: DETECTING — YOLO baseline v0 (IMMUTABLE)
        # ------------------------------------------------------------------
        item.state = "DETECTING"
        image.status = "DETECTING"
        db.commit()

        v0_version = _get_existing_baseline_v0(db, image.id)
        if v0_version is None:
            det = run_yolo_detection(
                image_path=img_path,
                class_map=dataset.class_map,
                model_version=job.model_version,
            )
            if (
                not job.model_version
                or job.model_version in ("string", "best-mvp.pt")
            ) and det.get("model_version"):
                job.model_version = str(det["model_version"])
            if image.width is None:
                image.width = int(det["image_width"])
            if image.height is None:
                image.height = int(det["image_height"])

            v0_version = AnnotationVersion(
                image_id=image.id,
                job_id=job.id,
                parent_version_id=None,
                version_number=0,
                version_tag="v0",
                status="PROVISIONAL",
                source="yolo_baseline",
                model_version=str(det.get("model_version", "")),
                is_baseline=True,
                diff_summary={},
            )
            v0_version.boxes = [
                Box(
                    class_id=int(b["class_id"]),
                    class_name=str(b["class_name"]),
                    x1=float(b["xyxy"][0]),
                    y1=float(b["xyxy"][1]),
                    x2=float(b["xyxy"][2]),
                    y2=float(b["xyxy"][3]),
                    confidence=float(b["confidence"]) if b.get("confidence") is not None else None,
                    provenance="yolo_baseline",
                )
                for b in det.get("boxes", [])
            ]
            db.add(v0_version)
            db.flush()

            det_ms = int(round(float(det.get("latency_ms", 0.0))))
            _record_event(
                db,
                job_id=job.id,
                image_id=image.id,
                step_index=step_idx,
                state="DETECTING",
                action="DETECT",
                tool_status="ok",
                reason=(
                    f"YOLO {v0_version.model_version} detected "
                    f"{len(v0_version.boxes)} baseline v0 box(es)."
                ),
                latency_ms=det_ms,
                output_version_id=v0_version.id,
                payload={
                    "box_count": len(v0_version.boxes),
                    "model_version": v0_version.model_version,
                },
            )
            step_idx += 1
            db.commit()
        else:
            _record_event(
                db,
                job_id=job.id,
                image_id=image.id,
                step_index=step_idx,
                state="DETECTING",
                action="DETECT",
                tool_status="skipped",
                reason=(
                    f"Reused existing immutable baseline v0 "
                    f"({len(v0_version.boxes)} box(es))."
                ),
                output_version_id=v0_version.id,
            )
            step_idx += 1
            db.commit()

        v0_boxes = _version_boxes_as_dicts(v0_version)
        width = image.width or 1
        height = image.height or 1

        # ------------------------------------------------------------------
        # STEP 3: CRITIQUING — Assign 1 of 4 standard M24 Risk Buckets
        # ------------------------------------------------------------------
        item.state = "CRITIQUING"
        image.status = "CRITIQUING"
        db.commit()

        critic_started = time.perf_counter()
        critic_report = run_critic(
            boxes=v0_boxes,
            image_width=width,
            image_height=height,
            image_path=img_path,
        )
        critic_ms = int(round((time.perf_counter() - critic_started) * 1000.0))
        risk_bucket = str(critic_report["risk_bucket"])
        risk_reasons = list(critic_report.get("reasons", []))

        image.risk_bucket = risk_bucket
        image.risk_reasons = risk_reasons
        _record_event(
            db,
            job_id=job.id,
            image_id=image.id,
            step_index=step_idx,
            state="CRITIQUING",
            risk_bucket=risk_bucket,
            action="CRITIC",
            tool_status="ok",
            reason="; ".join(risk_reasons) or f"Assigned {risk_bucket}",
            latency_ms=critic_ms,
            input_version_id=v0_version.id,
            payload=critic_report,
        )
        step_idx += 1
        db.commit()

        # ------------------------------------------------------------------
        # STEP 4: ROUTING -> REPAIRING (MemoryStat + max_actions + budget_ms)
        # ------------------------------------------------------------------
        item.state = "ROUTING"
        image.status = "ROUTING"
        db.commit()

        if risk_bucket == "LOW_RISK":
            audit_hit = should_audit_low_risk(image.id, job.audit_seed, job.audit_ratio)
            image.audit_selected = audit_hit
            if audit_hit:
                _record_event(
                    db,
                    job_id=job.id,
                    image_id=image.id,
                    step_index=step_idx,
                    state="ROUTING",
                    risk_bucket=risk_bucket,
                    action="AUDIT",
                    tool_status="ok",
                    reason=(
                        f"LOW_RISK selected for deterministic audit "
                        f"(seed={job.audit_seed}, ratio={job.audit_ratio})."
                    ),
                    input_version_id=v0_version.id,
                )
                final_state = "REVIEW_REQUIRED"
            else:
                _record_event(
                    db,
                    job_id=job.id,
                    image_id=image.id,
                    step_index=step_idx,
                    state="ROUTING",
                    risk_bucket=risk_bucket,
                    action="STOP",
                    tool_status="ok",
                    reason="LOW_RISK image kept at baseline v0.",
                    input_version_id=v0_version.id,
                )
                final_state = "PROVISIONAL"

            item.state = final_state
            image.status = final_state
            item.finished_at = datetime.now(UTC)
            db.commit()
            return True

        # High-risk image: consult MemoryStat and execute repair within budget
        memory_stats = list(MemoryRepository(db).list_memory_stats(risk_bucket=risk_bucket))
        tried_actions: set[str] = set()
        repaired_version: AnnotationVersion | None = None
        final_state = "REVIEW_REQUIRED"

        while True:
            decision = choose_next_action(
                risk_bucket=risk_bucket,
                memory_stats=memory_stats,
                tried_actions=tried_actions,
                actions_used=item.actions_used,
                max_actions=job.max_actions,
                budget_used_ms=item.budget_used_ms,
                budget_ms=job.budget_ms,
            )

            if decision.action in ("REVIEW", "STOP"):
                final_state = "REVIEW_REQUIRED" if decision.action == "REVIEW" else "PROVISIONAL"
                _record_event(
                    db,
                    job_id=job.id,
                    image_id=image.id,
                    step_index=step_idx,
                    state=final_state,
                    risk_bucket=risk_bucket,
                    action=decision.action,
                    tool_status=decision.tool_status,
                    utility_score=decision.utility_score,
                    reason=decision.reason,
                    input_version_id=v0_version.id,
                )
                step_idx += 1
                break

            # Execute selected repair tool (SAHI / DINO)
            tried_actions.add(decision.action)
            item.state = "REPAIRING"
            image.status = "REPAIRING"
            db.commit()

            remaining_sec = (
                max(1.0, (job.budget_ms - item.budget_used_ms) / 1000.0)
                if job.budget_ms > 0
                else None
            )
            tool_result = run_repair_tool(
                tool=decision.action,
                image_path=img_path,
                class_map=dataset.class_map,
                model_version=job.model_version,
                timeout_sec=remaining_sec,
            )
            tool_ms = int(round(float(tool_result.get("latency_ms", 0.0))))
            item.actions_used += 1
            item.budget_used_ms += tool_ms
            tool_status = str(tool_result.get("status", "error"))

            if tool_status == "ok":
                merged = run_merge_and_diff(
                    baseline_boxes=v0_boxes,
                    repair_boxes=list(tool_result.get("boxes", [])),
                )
                ann_repo = AnnotationRepository(db)
                next_num = max(1, ann_repo.next_version_number(image.id))
                source_tag = "sahi_repair" if decision.action == "SAHI" else "dino_repair"
                added_count = len(merged["diff"]["added"])
                kept_count = len(merged["diff"]["kept"])

                repaired_version = AnnotationVersion(
                    image_id=image.id,
                    job_id=job.id,
                    parent_version_id=v0_version.id,
                    version_number=next_num,
                    version_tag=f"v{next_num}",
                    status="PROVISIONAL",
                    source=source_tag,
                    model_version=v0_version.model_version,
                    is_baseline=False,
                    diff_summary={
                        "added": added_count,
                        "modified": len(merged["diff"]["modified"]),
                        "kept": kept_count,
                        "removed": len(merged["diff"]["removed"]),
                        "baseline_unchanged": bool(merged.get("baseline_unchanged", True)),
                    },
                )
                v0_len = len(v0_boxes)
                repaired_version.boxes = [
                    Box(
                        class_id=int(b["class_id"]),
                        class_name=str(b["class_name"]),
                        x1=float(b["xyxy"][0]),
                        y1=float(b["xyxy"][1]),
                        x2=float(b["xyxy"][2]),
                        y2=float(b["xyxy"][3]),
                        confidence=(
                            float(b["confidence"]) if b.get("confidence") is not None else None
                        ),
                        provenance=normalize_provenance(b.get("provenance"), "merged"),
                        diff_status="kept" if idx < v0_len else "added",
                    )
                    for idx, b in enumerate(merged["boxes"])
                ]
                db.add(repaired_version)
                db.flush()

                _record_event(
                    db,
                    job_id=job.id,
                    image_id=image.id,
                    step_index=step_idx,
                    state="REPAIRING",
                    risk_bucket=risk_bucket,
                    action=decision.action,
                    tool_status="ok",
                    utility_score=decision.utility_score,
                    reason=(
                        f"{decision.reason} Repair succeeded: "
                        f"+{added_count} box(es) -> {repaired_version.version_tag}."
                    ),
                    latency_ms=tool_ms,
                    input_version_id=v0_version.id,
                    output_version_id=repaired_version.id,
                    payload=repaired_version.diff_summary,
                )
                step_idx += 1
                final_state = (
                    "REVIEW_REQUIRED"
                    if risk_bucket == "AMBIGUOUS" or added_count == 0
                    else "PROVISIONAL"
                )
                break

            # Tool unavailable / timeout / oom / error -> truthful log + try fallback
            err_reason = str(tool_result.get("error_reason", f"{decision.action} failed"))
            _record_event(
                db,
                job_id=job.id,
                image_id=image.id,
                step_index=step_idx,
                state="REPAIRING",
                risk_bucket=risk_bucket,
                action=decision.action,
                tool_status=tool_status,
                utility_score=decision.utility_score,
                reason=f"{decision.action} {tool_status}: {err_reason}",
                latency_ms=tool_ms,
                input_version_id=v0_version.id,
                payload={"error_reason": err_reason},
            )
            step_idx += 1
            db.commit()

        item.state = final_state
        image.status = final_state
        item.finished_at = datetime.now(UTC)
        db.commit()
        return True

    except Exception as exc:
        logger.exception("Pipeline error on job=%s image=%s", job.id, image.id)
        db.rollback()
        err_msg = f"{type(exc).__name__}: {exc}"
        # Re-fetch cleanly after rollback to mark isolated per-image failure
        failed_item = db.get(JobItem, item.id)
        failed_image = db.get(Image, image.id)
        if failed_item is not None:
            failed_item.state = "FAILED"
            failed_item.error_message = err_msg
            failed_item.finished_at = datetime.now(UTC)
        if failed_image is not None:
            failed_image.status = "FAILED"
        _record_event(
            db,
            job_id=job.id,
            image_id=image.id,
            step_index=_next_step_index(db, image.id),
            state="FAILED",
            risk_bucket=failed_image.risk_bucket if failed_image else None,
            action="REVIEW",
            tool_status="error",
            reason=f"Isolated per-image pipeline failure: {err_msg}",
            payload={"error": err_msg},
        )
        db.commit()
        return False
    finally:
        stack.close()
