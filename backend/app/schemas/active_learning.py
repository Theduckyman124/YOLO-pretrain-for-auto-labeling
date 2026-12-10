"""Pydantic v2 DTOs for M24 v2 Active Learning for Critic endpoints (/al/*)."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import ImageState, QualityStatus, SplitType


class RoundStatus(StrEnum):
    QUEUED = "QUEUED"
    SCORING = "SCORING"
    SELECTING = "SELECTING"
    READY = "READY"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    COMPLETED_WITH_ERRORS = "COMPLETED_WITH_ERRORS"
    FAILED = "FAILED"


class SelectionSourceType(StrEnum):
    TOP_RISK = "top_risk"
    AUDIT = "audit"


class SelectionReviewStatus(StrEnum):
    PENDING = "PENDING"
    IN_REVIEW = "IN_REVIEW"
    VERIFIED = "VERIFIED"
    CANCELLED = "CANCELLED"


class ALRoundCreate(BaseModel):
    dataset_id: uuid.UUID
    budget_b: int = Field(default=10, ge=0, le=5000)
    seed: int = Field(default=42)
    critic_version: str | None = Field(
        default=None,
        max_length=128,
        description="Optional Critic version override; defaults to current active CriticVersion.",
    )
    run_sync: bool = Field(
        default=False,
        description=(
            "If true, runs scoring & selection synchronously before returning "
            "(useful for tests)."
        ),
    )


class ALRoundRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    round_index: int
    budget_b: int
    seed: int
    critic_version: str
    config_hash: str
    status: RoundStatus
    pool_size: int
    selected_count: int
    top_risk_count: int
    audit_count: int
    verified_count: int
    error_count: int
    yield_rate: float | None = None
    pool_manifest: dict[str, Any]
    metrics_summary: dict[str, Any]
    error_message: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="after")
    def compute_yield_rate(self) -> ALRoundRead:
        if self.verified_count > 0:
            self.yield_rate = round(self.error_count / self.verified_count, 4)
        else:
            self.yield_rate = None
        return self


class ALQueueItemRead(BaseModel):
    selection_id: uuid.UUID
    round_id: uuid.UUID
    image_id: uuid.UUID
    external_image_id: int
    filename: str
    width: int | None
    height: int | None
    split: SplitType
    v0_id: uuid.UUID
    latest_version_id: uuid.UUID | None
    verified_version_id: uuid.UUID | None
    rank: int
    selection_source: SelectionSourceType
    score: float = Field(..., ge=0.0, le=100.0)
    score_type: Literal["ranking_score"] = "ranking_score"
    risk_flags: dict[str, Any] = Field(default_factory=dict)
    reasons: list[str] = Field(default_factory=list)
    missing_signals: list[str] = Field(default_factory=list)
    review_status: SelectionReviewStatus
    image_status: ImageState
    quality_status: QualityStatus
    critic_version: str
    error_label_y: int | None = None


class ALTrainRequest(BaseModel):
    dataset_id: uuid.UUID | None = Field(
        default=None,
        description=(
            "Optional dataset filter; if omitted, uses active feedbacks across all "
            "datasets (excluding test)."
        ),
    )
    cal_budget_b: int = Field(default=10, ge=1, le=500)
    cal_seed: int = Field(default=42)
    actor: str = Field(default="system", max_length=128)
    candidate_version_id: str | None = Field(default=None, max_length=128)
    run_sync: bool = Field(default=False)


class ALTrainResponse(BaseModel):
    status: str
    active_version_id: str
    candidate_version_id: str | None = None
    data_gate_passed: bool | None = None
    activation_gate_passed: bool | None = None
    activated: bool = False
    reason: str
    train_count: int = 0
    cal_count: int = 0
    cal_metrics: dict[str, Any] = Field(default_factory=dict)


class CriticVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_id: str
    model_type: str
    artifact_path: str | None
    artifact_hash: str | None
    feature_version: str
    config_hash: str
    train_manifest: dict[str, Any]
    cal_manifest: dict[str, Any]
    cal_metrics: dict[str, Any]
    gate_passed: bool
    gate_reason: str | None
    parent_version_id: str | None
    is_active: bool
    created_at: datetime


class CriticActivationLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    action: str
    from_version_id: str | None
    to_version_id: str | None
    actor: str
    reason: str
    metrics_snapshot: dict[str, Any]
    created_at: datetime


class CriticVersionsListResponse(BaseModel):
    active_version_id: str
    versions: list[CriticVersionRead]
    activation_logs: list[CriticActivationLogRead]


class CriticRollbackRequest(BaseModel):
    actor: str = Field(default="admin", min_length=1, max_length=128)
    reason: str = Field(..., min_length=3, max_length=500)


class CriticRollbackResponse(BaseModel):
    status: str
    previous_active_version_id: str | None
    active_version_id: str
    log: CriticActivationLogRead
