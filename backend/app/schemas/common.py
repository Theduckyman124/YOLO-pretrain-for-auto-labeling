"""Core Pydantic v2 Enums & DTOs aligned with docs/M24 - MVP.docx & plan.md."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SplitType(StrEnum):
    TRAIN = "train"
    VAL = "val"
    CALIBRATION = "calibration"
    TEST = "test"
    UNASSIGNED = "unassigned"


class ImageState(StrEnum):
    CREATED = "CREATED"
    VALIDATED = "VALIDATED"
    DETECTING = "DETECTING"
    CRITIQUING = "CRITIQUING"
    ROUTING = "ROUTING"
    REPAIRING = "REPAIRING"
    PROVISIONAL = "PROVISIONAL"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    IN_REVIEW = "IN_REVIEW"
    VERIFIED = "VERIFIED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class JobStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    COMPLETED_WITH_ERRORS = "COMPLETED_WITH_ERRORS"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class RiskBucket(StrEnum):
    SMALL_DENSE = "SMALL_DENSE"
    MISSING_SUSPECTED = "MISSING_SUSPECTED"
    AMBIGUOUS = "AMBIGUOUS"
    LOW_RISK = "LOW_RISK"


class QualityStatus(StrEnum):
    PASS = "PASS"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    FAIL = "FAIL"
    PENDING = "PENDING"


def compute_quality_status(image_status: str, is_valid: bool = True) -> QualityStatus:
    """Map technical pipeline state into clear PASS / NEEDS_REVIEW / FAIL / PENDING."""
    if not is_valid or image_status == ImageState.FAILED.value:
        return QualityStatus.FAIL
    if image_status in (ImageState.PROVISIONAL.value, ImageState.VERIFIED.value):
        return QualityStatus.PASS
    if image_status in (ImageState.REVIEW_REQUIRED.value, ImageState.IN_REVIEW.value):
        return QualityStatus.NEEDS_REVIEW
    return QualityStatus.PENDING


class AnnotationStatus(StrEnum):
    PROVISIONAL = "PROVISIONAL"
    VERIFIED = "VERIFIED"


class ActionType(StrEnum):
    VALIDATE = "VALIDATE"
    DETECT = "DETECT"
    CRITIC = "CRITIC"
    SAHI = "SAHI"
    DINO = "DINO"
    REVIEW = "REVIEW"
    STOP = "STOP"
    AUDIT = "AUDIT"
    EXPORT = "EXPORT"
    IMPORT_REVIEW = "IMPORT_REVIEW"


class ToolStatus(StrEnum):
    OK = "ok"
    UNAVAILABLE = "unavailable"
    TIMEOUT = "timeout"
    OOM = "oom"
    ERROR = "error"
    SKIPPED = "skipped"
    BUDGET_EXCEEDED = "budget_exceeded"


# ---------------------------------------------------------------------------
# Common Envelopes
# ---------------------------------------------------------------------------
class ErrorEnvelope(BaseModel):
    error_code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: str
    database: str
    database_detail: str | None = None
    storage: str | None = None
    storage_detail: str | None = None
    timestamp: datetime


# ---------------------------------------------------------------------------
# Dataset & Image
# ---------------------------------------------------------------------------
class DatasetCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "bdd100k_demo",
                "description": "BDD100K traffic dataset for M24 MVP",
                "split": "train",
                "class_map": {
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
                },
                "storage_path": None,
            }
        }
    )

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(default=None)
    split: SplitType = SplitType.TRAIN
    class_map: dict[str, str] = Field(
        default_factory=lambda: {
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
        },
        description="BDD100K class_id (numeric string '0'..'9') -> class_name mapping",
    )
    storage_path: str | None = None

    @model_validator(mode="after")
    def validate_class_map_keys(self) -> DatasetCreate:
        for key, value in self.class_map.items():
            if not str(key).isdigit():
                raise ValueError(
                    f"class_map key '{key}' must be a non-negative integer string (e.g. '0', '1')."
                )
            if not str(value).strip():
                raise ValueError(f"class_map value for key '{key}' cannot be empty.")
        return self


class DatasetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    split: SplitType
    class_map: dict[str, Any]
    storage_path: str | None
    total_files: int
    valid_images: int
    corrupt_files: int
    duplicate_files: int
    validation_report: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class ImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    external_image_id: int
    filename: str
    width: int | None
    height: int | None
    sha256: str
    source_group: str | None
    split: SplitType
    is_valid: bool
    invalid_reason: str | None
    status: ImageState
    quality_status: QualityStatus = QualityStatus.PENDING
    risk_bucket: RiskBucket | None
    risk_reasons: list[Any]
    audit_selected: bool
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="after")
    def populate_quality_status(self) -> ImageRead:
        self.quality_status = compute_quality_status(self.status.value, self.is_valid)
        return self


# ---------------------------------------------------------------------------
# Job
# ---------------------------------------------------------------------------
class JobCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "dataset_id": "00000000-0000-0000-0000-000000000000",
                "max_actions": 1,
                "budget_ms": 50000,
                "audit_seed": 42,
                "audit_ratio": 0.05,
                "model_version": "best-ver3.pt",
            }
        }
    )

    dataset_id: uuid.UUID
    max_actions: int = Field(default=1, ge=0, le=10)
    budget_ms: int = Field(default=50000, ge=0)
    audit_seed: int = Field(default=42)
    audit_ratio: float = Field(default=0.05, ge=0.0, le=1.0)
    model_version: str | None = Field(default="best-ver3.pt")


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    status: JobStatus
    max_actions: int
    budget_ms: int
    audit_seed: int
    audit_ratio: float
    model_version: str | None
    total_count: int
    processed_count: int
    failed_count: int
    elapsed_ms: int
    progress_pct: float = 0.0
    error_message: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="after")
    def compute_progress(self) -> JobRead:
        if self.total_count > 0:
            self.progress_pct = round(
                (self.processed_count + self.failed_count) / self.total_count * 100.0, 2
            )
        return self


class JobItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    image_id: uuid.UUID
    state: ImageState
    actions_used: int
    budget_used_ms: int
    retry_count: int
    error_message: str | None
    started_at: datetime | None
    finished_at: datetime | None
    updated_at: datetime


# ---------------------------------------------------------------------------
# AnnotationVersion & Box
# ---------------------------------------------------------------------------
class BoxIn(BaseModel):
    class_id: int = Field(..., ge=0)
    class_name: str = Field(..., min_length=1, max_length=128)
    x1: float = Field(..., ge=0.0)
    y1: float = Field(..., ge=0.0)
    x2: float
    y2: float
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    provenance: str = "human"
    attributes: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_xyxy(self) -> BoxIn:
        if self.x2 <= self.x1 or self.y2 <= self.y1:
            raise ValueError("Bounding box must satisfy x2 > x1 and y2 > y1.")
        return self


class BoxRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_id: uuid.UUID
    class_id: int
    class_name: str
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float | None
    provenance: str
    diff_status: str | None
    source_box_id: uuid.UUID | None
    attributes: dict[str, Any]
    created_at: datetime


class AnnotationVersionCreate(BaseModel):
    job_id: uuid.UUID | None = None
    parent_version_id: uuid.UUID | None = None
    status: AnnotationStatus = AnnotationStatus.PROVISIONAL
    source: str = Field(
        default="yolo_baseline",
        pattern=(
            "^(yolo_baseline|sahi_repair|dino_repair|merged_repair|"
            "web_draft|web_review|cvat_import|ground_truth)$"
        ),
    )
    model_version: str | None = Field(default="yolov8n.pt", max_length=128)
    is_baseline: bool = False
    diff_summary: dict[str, Any] = Field(default_factory=dict)
    boxes: list[BoxIn] = Field(default_factory=list)


class AnnotationVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    image_id: uuid.UUID
    job_id: uuid.UUID | None
    parent_version_id: uuid.UUID | None
    version_number: int
    version_tag: str
    status: AnnotationStatus
    source: str
    model_version: str | None
    is_baseline: bool
    diff_summary: dict[str, Any]
    created_at: datetime
    boxes: list[BoxRead] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# ActionEvent (Trace)
# ---------------------------------------------------------------------------
class ActionEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID | None
    image_id: uuid.UUID
    step_index: int
    state: ImageState
    risk_bucket: RiskBucket | None
    action: ActionType
    tool_status: ToolStatus
    utility_score: float | None
    reason: str
    latency_ms: int
    input_version_id: uuid.UUID | None
    output_version_id: uuid.UUID | None
    payload: dict[str, Any]
    created_at: datetime


# ---------------------------------------------------------------------------
# ReviewEvent
# ---------------------------------------------------------------------------
class ReviewCreate(BaseModel):
    review_id: uuid.UUID = Field(..., description="Client UUID for idempotency (AC09)")
    idempotency_key: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
        description="Optional explicit idempotency key (defaults to str(review_id))",
    )
    reviewed_version_id: uuid.UUID | None = Field(
        default=None,
        description="Strict version ID being reviewed (returns 409 Conflict if stale/mismatched)",
    )
    base_version_id: uuid.UUID | None = None
    round_id: uuid.UUID | None = Field(
        default=None,
        description="Optional Active Learning round ID linked to this review",
    )
    source: str = Field(default="web_ui", pattern="^(web_ui|cvat_import)$")
    reviewer: str = Field(default="anonymous", max_length=128)
    complete: bool = Field(
        default=False,
        description=(
            "Only complete=true creates a VERIFIED version, appends critic_feedbacks "
            "and updates MemoryStat."
        ),
    )
    boxes: list[BoxIn] = Field(default_factory=list)
    notes: str | None = None


class ReviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    review_id: uuid.UUID
    idempotency_key: str | None = None
    dataset_id: uuid.UUID
    image_id: uuid.UUID
    base_version_id: uuid.UUID | None
    reviewed_version_id: uuid.UUID | None = None
    result_version_id: uuid.UUID | None
    source: str
    reviewer: str
    complete: bool
    added_boxes: int
    modified_boxes: int
    removed_boxes: int
    edit_rate: float | None
    delta_f1: float | None
    new_fp_rate: float | None
    memory_updated: bool
    memory_skip_reason: str | None
    feedback_id: uuid.UUID | None = None
    error_label_y: int | None = None
    idempotent_replay: bool = False
    created_at: datetime


# ---------------------------------------------------------------------------
# MemoryStat & Benchmark
# ---------------------------------------------------------------------------
class MemoryStatRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    risk_bucket: RiskBucket
    action: str
    n: int
    k: int
    delta_f1: float
    fp_rate: float
    avg_cost_ms: float
    prior_n: float
    prior_delta_f1: float
    prior_fp_rate: float
    prior_cost_ms: float
    stat_source: str
    updated_at: datetime


class BenchmarkCreate(BaseModel):
    dataset_id: uuid.UUID | None = None
    job_id: uuid.UUID | None = None
    name: str = Field(..., min_length=1, max_length=255)
    method: str = Field(..., min_length=1, max_length=64)
    split: SplitType = SplitType.VAL
    model_version: str = Field(..., min_length=1, max_length=128)
    checkpoint_path: str | None = None
    image_count: int = Field(default=0, ge=0)
    precision: float | None = Field(default=None, ge=0.0, le=1.0)
    recall: float | None = Field(default=None, ge=0.0, le=1.0)
    f1: float | None = Field(default=None, ge=0.0, le=1.0)
    delta_f1: float | None = None
    new_fp_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    edit_rate: float | None = Field(default=None, ge=0.0)
    avg_latency_ms: float | None = Field(default=None, ge=0.0)
    unavailable_tools: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)


class BenchmarkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID | None
    job_id: uuid.UUID | None
    name: str
    method: str
    split: SplitType
    model_version: str
    checkpoint_path: str | None
    image_count: int
    precision: float | None
    recall: float | None
    f1: float | None
    delta_f1: float | None
    new_fp_rate: float | None
    edit_rate: float | None
    avg_latency_ms: float | None
    unavailable_tools: list[Any]
    details: dict[str, Any]
    created_at: datetime
