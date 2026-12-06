"""Background async Job Worker processing queued JobItems with DB checkpoints (A3-02/A3-03)."""
from __future__ import annotations

import logging
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from sqlalchemy import select

from app.db.models import Dataset, Image, Job, JobItem
from app.db.session import SessionLocal
from app.services.pipeline_service import process_single_job_item

logger = logging.getLogger(__name__)

# Single worker thread serializes model inference to protect 2GB VRAM GPUs (R10)
_JOB_EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix="m24-job-worker")


def run_job_in_background(job_id: uuid.UUID) -> None:
    """Execute all pending JobItems for a job with per-image PostgreSQL checkpointing."""
    started = time.perf_counter()
    with SessionLocal() as db:
        job = db.get(Job, job_id)
        if job is None:
            logger.warning("Job %s not found; skipping worker execution.", job_id)
            return
        if job.status == "CANCELLED":
            logger.info("Job %s already CANCELLED; skipping.", job_id)
            return

        dataset = db.get(Dataset, job.dataset_id)
        if dataset is None:
            job.status = "FAILED"
            job.error_message = "Associated dataset not found."
            job.finished_at = datetime.now(UTC)
            db.commit()
            return

        job.status = "RUNNING"
        if job.started_at is None:
            job.started_at = datetime.now(UTC)
        job.error_message = None
        db.commit()

        pending_item_ids = list(
            db.scalars(
                select(JobItem.id)
                .where(
                    JobItem.job_id == job_id,
                    JobItem.state.in_(["CREATED", "VALIDATED"]),
                )
                .order_by(JobItem.id.asc())
            ).all()
        )

        if not pending_item_ids:
            job.status = "COMPLETED" if job.failed_count == 0 else "COMPLETED_WITH_ERRORS"
            job.finished_at = datetime.now(UTC)
            job.elapsed_ms = int(round((time.perf_counter() - started) * 1000.0))
            db.commit()
            return

        logger.info(
            "Starting job %s (%d pending images, max_actions=%d, budget_ms=%d)",
            job_id,
            len(pending_item_ids),
            job.max_actions,
            job.budget_ms,
        )

        for item_id in pending_item_ids:
            # Refresh job before each image to honor cancellation immediately (AC11)
            db.expire_all()
            job = db.get(Job, job_id)
            if job is None or job.status == "CANCELLED":
                logger.info("Job %s cancelled mid-run; stopping cleanly.", job_id)
                return

            item = db.get(JobItem, item_id)
            if item is None or item.state not in ("CREATED", "VALIDATED"):
                continue
            image = db.get(Image, item.image_id)
            dataset = db.get(Dataset, job.dataset_id)
            if image is None or dataset is None:
                continue

            ok = process_single_job_item(db, job, dataset, item, image)

            # Re-read job & update aggregate counters accurately from JobItems
            job = db.get(Job, job_id)
            if job is not None:
                items = db.scalars(select(JobItem).where(JobItem.job_id == job_id)).all()
                job.total_count = len(items)
                job.processed_count = sum(
                    1
                    for it in items
                    if it.state in ("PROVISIONAL", "REVIEW_REQUIRED", "VERIFIED")
                )
                job.failed_count = sum(1 for it in items if it.state == "FAILED")
                job.elapsed_ms = int(round((time.perf_counter() - started) * 1000.0))
                db.commit()

            logger.debug("Job %s item %s finished ok=%s", job_id, item_id, ok)

        # Finalize job status & surface first item error on job.error_message
        db.expire_all()
        job = db.get(Job, job_id)
        if job is not None and job.status != "CANCELLED":
            if job.failed_count == 0:
                job.status = "COMPLETED"
                job.error_message = None
            elif job.processed_count > 0:
                job.status = "COMPLETED_WITH_ERRORS"
            else:
                job.status = "FAILED"
            if job.failed_count > 0:
                first_err = db.scalar(
                    select(JobItem.error_message)
                    .where(JobItem.job_id == job_id, JobItem.state == "FAILED")
                    .limit(1)
                )
                job.error_message = first_err
            job.elapsed_ms = int(round((time.perf_counter() - started) * 1000.0))
            job.finished_at = datetime.now(UTC)
            db.commit()
            logger.info(
                "Finished job %s status=%s processed=%d failed=%d elapsed_ms=%d",
                job.id,
                job.status,
                job.processed_count,
                job.failed_count,
                job.elapsed_ms,
            )


def submit_job(job_id: uuid.UUID) -> None:
    """Enqueue a job for asynchronous background execution."""
    _JOB_EXECUTOR.submit(run_job_in_background, job_id)
