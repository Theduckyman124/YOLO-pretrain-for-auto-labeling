"""SQLAlchemy 2.0 ORM Models for M24 PostgreSQL Schema (16 tables: 10 v1 + 6 v2 AL).

Core 7 entities from docs/M24 - MVP.docx:
  1. Dataset (datasets)
  2. Job (jobs)
  3. AnnotationVersion (annotation_versions)
  4. Box (boxes)
  5. ActionEvent (action_events)
  6. ReviewEvent (review_events)
  7. MemoryStat (memory_stats)
Supporting 3 entities from plan.md:
  8. Image (images)
  9. JobItem (job_items)
 10. Benchmark (benchmarks)
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Double,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAtMixin, TimestampMixin


class Dataset(TimestampMixin, Base):
    __tablename__ = "datasets"
    __table_args__ = (
        CheckConstraint(
            "split IN ('train', 'val', 'calibration', 'test', 'unassigned')",
            name="ck_datasets_split",
        ),
        CheckConstraint("total_files >= 0", name="ck_datasets_total_files"),
        CheckConstraint("valid_images >= 0", name="ck_datasets_valid_images"),
        CheckConstraint("corrupt_files >= 0", name="ck_datasets_corrupt_files"),
        CheckConstraint("duplicate_files >= 0", name="ck_datasets_duplicate_files"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    split: Mapped[str] = mapped_column(String(32), nullable=False, default="train")
    class_map: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    storage_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_files: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    valid_images: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    corrupt_files: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duplicate_files: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    validation_report: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )

    images: Mapped[list[Image]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    jobs: Mapped[list[Job]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )


class Image(TimestampMixin, Base):
    __tablename__ = "images"
    __table_args__ = (
        UniqueConstraint(
            "dataset_id", "external_image_id", name="uq_images_dataset_external_id"
        ),
        Index(
            "uq_images_dataset_sha256_valid",
            "dataset_id",
            "sha256",
            unique=True,
            postgresql_where=text("is_valid = TRUE"),
        ),
        Index("idx_images_dataset_status", "dataset_id", "status"),
        Index("idx_images_dataset_risk", "dataset_id", "risk_bucket"),
        Index(
            "idx_images_dataset_audit",
            "dataset_id",
            "audit_selected",
            postgresql_where=text("audit_selected = TRUE"),
        ),
        Index("idx_images_source_group", "dataset_id", "source_group"),
        CheckConstraint("external_image_id > 0", name="ck_images_external_id"),
        CheckConstraint("width IS NULL OR width > 0", name="ck_images_width"),
        CheckConstraint("height IS NULL OR height > 0", name="ck_images_height"),
        CheckConstraint(
            "file_size_bytes IS NULL OR file_size_bytes >= 0",
            name="ck_images_file_size",
        ),
        CheckConstraint(
            "split IN ('train', 'val', 'calibration', 'test', 'unassigned')",
            name="ck_images_split",
        ),
        CheckConstraint(
            "status IN ('CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING', "
            "'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED', "
            "'IN_REVIEW', 'VERIFIED', 'FAILED', 'CANCELLED')",
            name="ck_images_status",
        ),
        CheckConstraint(
            "risk_bucket IS NULL OR risk_bucket IN "
            "('SMALL_DENSE', 'MISSING_SUSPECTED', 'AMBIGUOUS', 'LOW_RISK')",
            name="ck_images_risk_bucket",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    external_image_id: Mapped[int] = mapped_column(Integer, nullable=False)
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    source_group: Mapped[str | None] = mapped_column(String(255), nullable=True)
    split: Mapped[str] = mapped_column(String(32), nullable=False, default="unassigned")
    is_valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    invalid_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="CREATED")
    risk_bucket: Mapped[str | None] = mapped_column(String(32), nullable=True)
    risk_reasons: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    audit_selected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    dataset: Mapped[Dataset] = relationship(back_populates="images")
    versions: Mapped[list[AnnotationVersion]] = relationship(
        back_populates="image", cascade="all, delete-orphan"
    )
    action_events: Mapped[list[ActionEvent]] = relationship(
        back_populates="image", cascade="all, delete-orphan"
    )
    review_events: Mapped[list[ReviewEvent]] = relationship(
        back_populates="image", cascade="all, delete-orphan"
    )


class Job(TimestampMixin, Base):
    __tablename__ = "jobs"
    __table_args__ = (
        Index("idx_jobs_dataset_id", "dataset_id"),
        Index("idx_jobs_status", "status"),
        CheckConstraint(
            "status IN ('QUEUED', 'RUNNING', 'COMPLETED', "
            "'COMPLETED_WITH_ERRORS', 'FAILED', 'CANCELLED')",
            name="ck_jobs_status",
        ),
        CheckConstraint("max_actions >= 0", name="ck_jobs_max_actions"),
        CheckConstraint("budget_ms >= 0", name="ck_jobs_budget_ms"),
        CheckConstraint(
            "audit_ratio >= 0.0 AND audit_ratio <= 1.0", name="ck_jobs_audit_ratio"
        ),
        CheckConstraint("total_count >= 0", name="ck_jobs_total_count"),
        CheckConstraint("processed_count >= 0", name="ck_jobs_processed_count"),
        CheckConstraint("failed_count >= 0", name="ck_jobs_failed_count"),
        CheckConstraint("elapsed_ms >= 0", name="ck_jobs_elapsed_ms"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="QUEUED")
    max_actions: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    budget_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=5000)
    audit_seed: Mapped[int] = mapped_column(Integer, nullable=False, default=42)
    audit_ratio: Mapped[float] = mapped_column(Double, nullable=False, default=0.05)
    model_version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    config_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    total_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    elapsed_ms: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    dataset: Mapped[Dataset] = relationship(back_populates="jobs")
    items: Mapped[list[JobItem]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class JobItem(Base):
    __tablename__ = "job_items"
    __table_args__ = (
        UniqueConstraint("job_id", "image_id", name="uq_job_items_job_image"),
        Index("idx_job_items_job_state", "job_id", "state"),
        Index("idx_job_items_image_id", "image_id"),
        CheckConstraint(
            "state IN ('CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING', "
            "'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED', "
            "'IN_REVIEW', 'VERIFIED', 'FAILED', 'CANCELLED')",
            name="ck_job_items_state",
        ),
        CheckConstraint("actions_used >= 0", name="ck_job_items_actions_used"),
        CheckConstraint("budget_used_ms >= 0", name="ck_job_items_budget_used_ms"),
        CheckConstraint("retry_count >= 0", name="ck_job_items_retry_count"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    image_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("images.id", ondelete="CASCADE"), nullable=False
    )
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="CREATED")
    actions_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    budget_used_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    job: Mapped[Job] = relationship(back_populates="items")


class AnnotationVersion(CreatedAtMixin, Base):
    __tablename__ = "annotation_versions"
    __table_args__ = (
        UniqueConstraint(
            "image_id", "version_number", name="uq_annotation_versions_image_num"
        ),
        Index("idx_annotation_versions_image_status", "image_id", "status"),
        Index("idx_annotation_versions_job_id", "job_id"),
        CheckConstraint("version_number >= 0", name="ck_annotation_versions_num"),
        CheckConstraint(
            "status IN ('PROVISIONAL', 'VERIFIED')",
            name="ck_annotation_versions_status",
        ),
        CheckConstraint(
            "source IN ('yolo_baseline', 'sahi_repair', 'dino_repair', "
            "'merged_repair', 'web_draft', 'web_review', 'cvat_import', 'ground_truth')",
            name="ck_annotation_versions_source",
        ),
        CheckConstraint(
            "NOT is_baseline OR status = 'PROVISIONAL'",
            name="ck_baseline_must_be_provisional",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    image_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("images.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True
    )
    parent_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="RESTRICT"),
        nullable=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    version_tag: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_baseline: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    diff_summary: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )

    image: Mapped[Image] = relationship(back_populates="versions")
    boxes: Mapped[list[Box]] = relationship(
        back_populates="version", cascade="all, delete-orphan"
    )


class Box(CreatedAtMixin, Base):
    __tablename__ = "boxes"
    __table_args__ = (
        Index("idx_boxes_version_id", "version_id"),
        Index("idx_boxes_version_class", "version_id", "class_id"),
        CheckConstraint("class_id >= 0", name="ck_boxes_class_id"),
        CheckConstraint("x1 >= 0.0", name="ck_boxes_x1"),
        CheckConstraint("y1 >= 0.0", name="ck_boxes_y1"),
        CheckConstraint("x2 > x1 AND y2 > y1", name="ck_boxes_valid_xyxy"),
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0.0 AND confidence <= 1.0)",
            name="ck_boxes_confidence",
        ),
        CheckConstraint(
            "provenance IN ('yolo_baseline', 'sahi', 'dino', 'merged', "
            "'cvat_import', 'human', 'ground_truth')",
            name="ck_boxes_provenance",
        ),
        CheckConstraint(
            "diff_status IS NULL OR diff_status IN ('kept', 'added', 'modified', 'removed')",
            name="ck_boxes_diff_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    class_id: Mapped[int] = mapped_column(Integer, nullable=False)
    class_name: Mapped[str] = mapped_column(String(128), nullable=False)
    x1: Mapped[float] = mapped_column(Double, nullable=False)
    y1: Mapped[float] = mapped_column(Double, nullable=False)
    x2: Mapped[float] = mapped_column(Double, nullable=False)
    y2: Mapped[float] = mapped_column(Double, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Double, nullable=True)
    provenance: Mapped[str] = mapped_column(
        String(64), nullable=False, default="yolo_baseline"
    )
    diff_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source_box_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("boxes.id", ondelete="SET NULL"), nullable=True
    )
    attributes: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )

    version: Mapped[AnnotationVersion] = relationship(back_populates="boxes")


class ActionEvent(CreatedAtMixin, Base):
    __tablename__ = "action_events"
    __table_args__ = (
        Index("idx_action_events_image_step", "image_id", "step_index", "created_at"),
        Index("idx_action_events_job_id", "job_id"),
        Index("idx_action_events_risk_action", "risk_bucket", "action"),
        CheckConstraint("step_index >= 0", name="ck_action_events_step"),
        CheckConstraint("latency_ms >= 0", name="ck_action_events_latency"),
        CheckConstraint(
            "state IN ('CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING', "
            "'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED', "
            "'IN_REVIEW', 'VERIFIED', 'FAILED', 'CANCELLED')",
            name="ck_action_events_state",
        ),
        CheckConstraint(
            "risk_bucket IS NULL OR risk_bucket IN "
            "('SMALL_DENSE', 'MISSING_SUSPECTED', 'AMBIGUOUS', 'LOW_RISK')",
            name="ck_action_events_risk_bucket",
        ),
        CheckConstraint(
            "action IN ('VALIDATE', 'DETECT', 'CRITIC', 'SAHI', 'DINO', "
            "'REVIEW', 'STOP', 'AUDIT', 'EXPORT', 'IMPORT_REVIEW')",
            name="ck_action_events_action",
        ),
        CheckConstraint(
            "tool_status IN ('ok', 'unavailable', 'timeout', 'oom', "
            "'error', 'skipped', 'budget_exceeded')",
            name="ck_action_events_tool_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=True
    )
    image_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("images.id", ondelete="CASCADE"), nullable=False
    )
    step_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    state: Mapped[str] = mapped_column(String(32), nullable=False)
    risk_bucket: Mapped[str | None] = mapped_column(String(32), nullable=True)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    tool_status: Mapped[str] = mapped_column(String(32), nullable=False, default="ok")
    utility_score: Mapped[float | None] = mapped_column(Double, nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    input_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    output_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )

    image: Mapped[Image] = relationship(back_populates="action_events")


class ReviewEvent(CreatedAtMixin, Base):
    __tablename__ = "review_events"
    __table_args__ = (
        Index("idx_review_events_dataset_id", "dataset_id"),
        Index("idx_review_events_image_id", "image_id"),
        Index("idx_review_events_complete", "complete"),
        Index(
            "uq_review_events_idempotency_key",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
        CheckConstraint(
            "source IN ('web_ui', 'cvat_import')", name="ck_review_events_source"
        ),
        CheckConstraint(
            "risk_bucket IS NULL OR risk_bucket IN "
            "('SMALL_DENSE', 'MISSING_SUSPECTED', 'AMBIGUOUS', 'LOW_RISK')",
            name="ck_review_events_risk_bucket",
        ),
        CheckConstraint(
            "evaluated_action IS NULL OR evaluated_action IN ('SAHI', 'DINO', 'REVIEW', 'STOP')",
            name="ck_review_events_eval_action",
        ),
        CheckConstraint("added_boxes >= 0", name="ck_review_events_added"),
        CheckConstraint("modified_boxes >= 0", name="ck_review_events_modified"),
        CheckConstraint("removed_boxes >= 0", name="ck_review_events_removed"),
        CheckConstraint(
            "edit_rate IS NULL OR edit_rate >= 0.0", name="ck_review_events_edit_rate"
        ),
        CheckConstraint(
            "new_fp_rate IS NULL OR (new_fp_rate >= 0.0 AND new_fp_rate <= 1.0)",
            name="ck_review_events_fp_rate",
        ),
        CheckConstraint(
            "NOT memory_updated OR complete = TRUE",
            name="ck_review_memory_only_when_complete",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    review_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, unique=True
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    image_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("images.id", ondelete="CASCADE"), nullable=False
    )
    base_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    result_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer: Mapped[str] = mapped_column(
        String(128), nullable=False, default="anonymous"
    )
    complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    risk_bucket: Mapped[str | None] = mapped_column(String(32), nullable=True)
    evaluated_action: Mapped[str | None] = mapped_column(String(32), nullable=True)
    added_boxes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    modified_boxes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    removed_boxes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    edit_rate: Mapped[float | None] = mapped_column(Double, nullable=True)
    delta_f1: Mapped[float | None] = mapped_column(Double, nullable=True)
    new_fp_rate: Mapped[float | None] = mapped_column(Double, nullable=True)
    memory_updated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    memory_skip_reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    image: Mapped[Image] = relationship(back_populates="review_events")


class MemoryStat(Base):
    __tablename__ = "memory_stats"
    __table_args__ = (
        UniqueConstraint(
            "risk_bucket", "action", name="uq_memory_stats_bucket_action"
        ),
        CheckConstraint(
            "risk_bucket IN ('SMALL_DENSE', 'MISSING_SUSPECTED', 'AMBIGUOUS', 'LOW_RISK')",
            name="ck_memory_stats_risk_bucket",
        ),
        CheckConstraint(
            "action IN ('SAHI', 'DINO', 'REVIEW', 'STOP')",
            name="ck_memory_stats_action",
        ),
        CheckConstraint("n >= 0", name="ck_memory_stats_n"),
        CheckConstraint("k >= 0 AND k <= n", name="ck_memory_stats_k"),
        CheckConstraint(
            "fp_rate >= 0.0 AND fp_rate <= 1.0", name="ck_memory_stats_fp_rate"
        ),
        CheckConstraint("avg_cost_ms >= 0.0", name="ck_memory_stats_cost"),
        CheckConstraint("prior_n >= 0.0", name="ck_memory_stats_prior_n"),
        CheckConstraint(
            "prior_fp_rate >= 0.0 AND prior_fp_rate <= 1.0",
            name="ck_memory_stats_prior_fp",
        ),
        CheckConstraint("prior_cost_ms >= 0.0", name="ck_memory_stats_prior_cost"),
        CheckConstraint(
            "stat_source IN ('cold_prior', 'val_calibration', 'observed')",
            name="ck_memory_stats_source",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    risk_bucket: Mapped[str] = mapped_column(String(32), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    n: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    k: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    delta_f1: Mapped[float] = mapped_column(Double, nullable=False, default=0.0)
    fp_rate: Mapped[float] = mapped_column(Double, nullable=False, default=0.0)
    avg_cost_ms: Mapped[float] = mapped_column(Double, nullable=False, default=0.0)
    prior_n: Mapped[float] = mapped_column(Double, nullable=False, default=5.0)
    prior_delta_f1: Mapped[float] = mapped_column(Double, nullable=False, default=0.0)
    prior_fp_rate: Mapped[float] = mapped_column(Double, nullable=False, default=0.05)
    prior_cost_ms: Mapped[float] = mapped_column(Double, nullable=False, default=0.0)
    stat_source: Mapped[str] = mapped_column(
        String(32), nullable=False, default="cold_prior"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class Benchmark(CreatedAtMixin, Base):
    __tablename__ = "benchmarks"
    __table_args__ = (
        Index("idx_benchmarks_dataset_id", "dataset_id"),
        Index("idx_benchmarks_method_split", "method", "split"),
        CheckConstraint(
            "split IN ('train', 'val', 'calibration', 'test', 'unassigned')",
            name="ck_benchmarks_split",
        ),
        CheckConstraint("image_count >= 0", name="ck_benchmarks_image_count"),
        CheckConstraint(
            "precision IS NULL OR (precision >= 0.0 AND precision <= 1.0)",
            name="ck_benchmarks_precision",
        ),
        CheckConstraint(
            "recall IS NULL OR (recall >= 0.0 AND recall <= 1.0)",
            name="ck_benchmarks_recall",
        ),
        CheckConstraint(
            "f1 IS NULL OR (f1 >= 0.0 AND f1 <= 1.0)",
            name="ck_benchmarks_f1",
        ),
        CheckConstraint(
            "new_fp_rate IS NULL OR (new_fp_rate >= 0.0 AND new_fp_rate <= 1.0)",
            name="ck_benchmarks_fp_rate",
        ),
        CheckConstraint(
            "edit_rate IS NULL OR edit_rate >= 0.0",
            name="ck_benchmarks_edit_rate",
        ),
        CheckConstraint(
            "avg_latency_ms IS NULL OR avg_latency_ms >= 0.0",
            name="ck_benchmarks_latency",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    method: Mapped[str] = mapped_column(String(64), nullable=False)
    split: Mapped[str] = mapped_column(String(32), nullable=False)
    model_version: Mapped[str] = mapped_column(String(128), nullable=False)
    checkpoint_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    precision: Mapped[float | None] = mapped_column(Double, nullable=True)
    recall: Mapped[float | None] = mapped_column(Double, nullable=True)
    f1: Mapped[float | None] = mapped_column(Double, nullable=True)
    delta_f1: Mapped[float | None] = mapped_column(Double, nullable=True)
    new_fp_rate: Mapped[float | None] = mapped_column(Double, nullable=True)
    edit_rate: Mapped[float | None] = mapped_column(Double, nullable=True)
    avg_latency_ms: Mapped[float | None] = mapped_column(Double, nullable=True)
    unavailable_tools: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )


# =============================================================================
# v2 Active Learning for Critic Entities (11..16 — migration 0002_active_learning)
# =============================================================================
class CriticVersion(CreatedAtMixin, Base):
    __tablename__ = "critic_versions"
    __table_args__ = (
        CheckConstraint(
            "model_type IN ('heuristic', 'logistic_regression')",
            name="ck_critic_versions_model_type",
        ),
        Index(
            "uq_critic_versions_single_active",
            "is_active",
            unique=True,
            postgresql_where=text("is_active = TRUE"),
        ),
    )

    version_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    model_type: Mapped[str] = mapped_column(String(32), nullable=False)
    artifact_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    artifact_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    feature_version: Mapped[str] = mapped_column(String(64), nullable=False)
    config_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    train_manifest: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    cal_manifest: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    cal_metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    gate_passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    gate_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    parent_version_id: Mapped[str | None] = mapped_column(
        String(128), ForeignKey("critic_versions.version_id", ondelete="SET NULL"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class CriticScore(CreatedAtMixin, Base):
    __tablename__ = "critic_scores"
    __table_args__ = (
        UniqueConstraint(
            "v0_id", "critic_version", "config_hash", name="uq_critic_scores_v0_version_cfg"
        ),
        Index("idx_critic_scores_image_id", "image_id"),
        Index("idx_critic_scores_version_score", "critic_version", "score"),
        CheckConstraint("score >= 0.0 AND score <= 100.0", name="ck_critic_scores_range"),
        CheckConstraint("score_type = 'ranking_score'", name="ck_critic_scores_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    image_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("images.id", ondelete="CASCADE"), nullable=False
    )
    v0_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    critic_version: Mapped[str] = mapped_column(
        String(128), ForeignKey("critic_versions.version_id", ondelete="RESTRICT"), nullable=False
    )
    feature_version: Mapped[str] = mapped_column(String(64), nullable=False)
    config_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    features: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    score: Mapped[float] = mapped_column(Double, nullable=False)
    score_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="ranking_score"
    )
    risk_flags: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    reasons: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    missing_signals: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )


class LearningRound(TimestampMixin, Base):
    __tablename__ = "learning_rounds"
    __table_args__ = (
        UniqueConstraint("dataset_id", "round_index", name="uq_learning_rounds_dataset_index"),
        Index("idx_learning_rounds_dataset_id", "dataset_id"),
        Index("idx_learning_rounds_status", "status"),
        CheckConstraint("round_index >= 1", name="ck_learning_rounds_index"),
        CheckConstraint("budget_b >= 0", name="ck_learning_rounds_budget"),
        CheckConstraint(
            "status IN ('QUEUED', 'SCORING', 'SELECTING', 'READY', "
            "'IN_PROGRESS', 'COMPLETED', 'COMPLETED_WITH_ERRORS', 'FAILED')",
            name="ck_learning_rounds_status",
        ),
        CheckConstraint("pool_size >= 0", name="ck_learning_rounds_pool_size"),
        CheckConstraint("selected_count >= 0", name="ck_learning_rounds_selected_count"),
        CheckConstraint("top_risk_count >= 0", name="ck_learning_rounds_top_risk_count"),
        CheckConstraint("audit_count >= 0", name="ck_learning_rounds_audit_count"),
        CheckConstraint("verified_count >= 0", name="ck_learning_rounds_verified_count"),
        CheckConstraint("error_count >= 0", name="ck_learning_rounds_error_count"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    round_index: Mapped[int] = mapped_column(Integer, nullable=False)
    budget_b: Mapped[int] = mapped_column(Integer, nullable=False)
    seed: Mapped[int] = mapped_column(Integer, nullable=False, default=42)
    critic_version: Mapped[str] = mapped_column(
        String(128), ForeignKey("critic_versions.version_id", ondelete="RESTRICT"), nullable=False
    )
    config_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="QUEUED")
    pool_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    selected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    top_risk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    audit_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    verified_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    pool_manifest: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    metrics_summary: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    selections: Mapped[list[LearningRoundSelection]] = relationship(
        back_populates="learning_round", cascade="all, delete-orphan"
    )


class LearningRoundSelection(TimestampMixin, Base):
    __tablename__ = "learning_round_selections"
    __table_args__ = (
        UniqueConstraint("round_id", "image_id", name="uq_al_selections_round_image"),
        Index(
            "uq_al_open_review_per_image",
            "image_id",
            unique=True,
            postgresql_where=text("review_status IN ('PENDING', 'IN_REVIEW')"),
        ),
        Index("idx_al_selections_round_rank", "round_id", "rank"),
        Index("idx_al_selections_image_status", "image_id", "review_status"),
        CheckConstraint("rank >= 1", name="ck_al_selections_rank"),
        CheckConstraint(
            "selection_source IN ('top_risk', 'audit')", name="ck_al_selections_source"
        ),
        CheckConstraint("score >= 0.0 AND score <= 100.0", name="ck_al_selections_score"),
        CheckConstraint(
            "review_status IN ('PENDING', 'IN_REVIEW', 'VERIFIED', 'CANCELLED')",
            name="ck_al_selections_review_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    round_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("learning_rounds.id", ondelete="CASCADE"), nullable=False
    )
    image_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("images.id", ondelete="CASCADE"), nullable=False
    )
    v0_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    critic_score_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("critic_scores.id", ondelete="SET NULL"), nullable=True
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    selection_source: Mapped[str] = mapped_column(String(16), nullable=False)
    score: Mapped[float] = mapped_column(Double, nullable=False)
    reasons: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    review_status: Mapped[str] = mapped_column(String(24), nullable=False, default="PENDING")
    verified_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="SET NULL"),
        nullable=True,
    )

    learning_round: Mapped[LearningRound] = relationship(back_populates="selections")


class CriticFeedback(CreatedAtMixin, Base):
    __tablename__ = "critic_feedbacks"
    __table_args__ = (
        Index(
            "uq_critic_feedbacks_active_v0_rule",
            "v0_id",
            "label_rule_version",
            unique=True,
            postgresql_where=text("is_active = TRUE"),
        ),
        Index("idx_critic_feedbacks_dataset_split_active", "dataset_id", "split", "is_active"),
        Index("idx_critic_feedbacks_round_id", "round_id"),
        Index("idx_critic_feedbacks_image_id", "image_id"),
        CheckConstraint("y IN (0, 1)", name="ck_critic_feedbacks_y"),
        CheckConstraint("matched_count >= 0", name="ck_critic_feedbacks_matched"),
        CheckConstraint("unmatched_v0_count >= 0", name="ck_critic_feedbacks_unmatched_v0"),
        CheckConstraint(
            "unmatched_verified_count >= 0", name="ck_critic_feedbacks_unmatched_verified"
        ),
        CheckConstraint(
            "split IN ('train', 'val', 'calibration', 'test', 'unassigned')",
            name="ck_critic_feedbacks_split",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    image_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("images.id", ondelete="CASCADE"), nullable=False
    )
    v0_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    verified_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("annotation_versions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    review_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("review_events.id", ondelete="SET NULL"), nullable=True
    )
    round_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("learning_rounds.id", ondelete="SET NULL"), nullable=True
    )
    label_rule_version: Mapped[str] = mapped_column(String(64), nullable=False)
    y: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    matched_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unmatched_v0_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unmatched_verified_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_types: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    split: Mapped[str] = mapped_column(String(32), nullable=False)
    source_group: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    superseded_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("critic_feedbacks.id", ondelete="SET NULL"), nullable=True
    )
    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )


class CriticActivationLog(CreatedAtMixin, Base):
    __tablename__ = "critic_activation_logs"
    __table_args__ = (
        Index("idx_critic_activation_logs_created_at", "created_at"),
        CheckConstraint(
            "action IN ('ACTIVATE', 'REJECT_GATE', 'ROLLBACK')",
            name="ck_critic_activation_logs_action",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    from_version_id: Mapped[str | None] = mapped_column(
        String(128), ForeignKey("critic_versions.version_id", ondelete="SET NULL"), nullable=True
    )
    to_version_id: Mapped[str | None] = mapped_column(
        String(128), ForeignKey("critic_versions.version_id", ondelete="SET NULL"), nullable=True
    )
    actor: Mapped[str] = mapped_column(String(128), nullable=False, default="system")
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    metrics_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
