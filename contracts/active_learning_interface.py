"""Shared Active Learning interface, dataclasses & config constants for M24 v2 (T01).

Contract owner: agent-3 (Backend Dev & Integration Owner)
Consumers:
  - agent-1: ai_engine/active_learning/ (features, scorer, sampler, labeler, trainer, benchmark)
  - agent-3: backend/app/services/ (al_engine_adapters, al_round, al_train, review)

All dataclasses are JSON-serializable via dataclasses.asdict() and carry no external
runtime dependencies (stdlib only) so both ai_engine and backend can import them cleanly.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, runtime_checkable

# ---------------------------------------------------------------------------
# Frozen v2 MVP Configuration & Hashing Constants (AL-M0)
# ---------------------------------------------------------------------------
FEATURE_VERSION: str = "al_feat_v1"
LABEL_RULE_VERSION: str = "iou_greedy_0.5_v1"
HEURISTIC_VERSION_ID: str = "heuristic_v0"
BENCHMARK_SEEDS: tuple[int, ...] = (7, 13, 21, 42, 99)

DEFAULT_AL_CONFIG: dict[str, Any] = {
    "config_version": "al_cfg_v1",
    "feature_version": FEATURE_VERSION,
    "label_rule_version": LABEL_RULE_VERSION,
    "score_type": "ranking_score",
    "heuristic_thresholds": {
        "low_conf_threshold": 0.45,
        "small_box_area_ratio": 0.01,
        "dense_box_count": 15,
        "duplicate_iou_threshold": 0.70,
    },
    "heuristic_weights": {
        "E_empty": 30,
        "L_low_conf": 25,
        "M_small_box": 20,
        "D_dense": 15,
        "Q_quality_or_dup": 10,
    },
    "sampler": {
        "default_budget_b": 10,
        "default_seed": 42,
        "audit_ratio": 0.20,
        "min_audit_when_k_ge_2": 1,
    },
    "error_labeler": {
        "match_iou_threshold": 0.50,
    },
    "retrain_gate": {
        "min_train_total": 100,
        "min_train_per_class": 20,
        "min_cal_total": 30,
        "min_cal_per_class": 5,
        "cal_budget_b": 10,
        "cal_seed": 42,
    },
    "benchmark_seeds": list(BENCHMARK_SEEDS),
}


def compute_config_hash(config: dict[str, Any] | None = None) -> str:
    """Deterministic SHA-256 hex digest of canonical JSON AL configuration."""
    payload = DEFAULT_AL_CONFIG if config is None else config
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_manifest_hash(entries: list[dict[str, Any]]) -> str:
    """Deterministic SHA-256 hex digest of a sorted split/pool manifest."""
    normalized = sorted(
        entries,
        key=lambda item: (
            str(item.get("image_id", "")),
            str(item.get("v0_id", "")),
            str(item.get("sha256", "")),
        ),
    )
    canonical = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


DEFAULT_CONFIG_HASH: str = compute_config_hash(DEFAULT_AL_CONFIG)

# ---------------------------------------------------------------------------
# Data Transfer Objects (Dataclasses)
# ---------------------------------------------------------------------------
ScoreType = Literal["ranking_score"]
SelectionSource = Literal["top_risk", "audit"]


@dataclass(frozen=True)
class BoxInput:
    """Single bounding box in pixel xyxy coordinates."""

    class_id: int
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float | None = None
    box_id: str | None = None
    class_name: str | None = None


@dataclass(frozen=True)
class ImageV0Input:
    """Immutable baseline v0 snapshot for one image."""

    image_id: str
    v0_id: str
    width: int | None
    height: int | None
    boxes: list[BoxInput] = field(default_factory=list)
    valid_class_ids: set[int] | None = None


@dataclass(frozen=True)
class FeatureVector:
    """Image-level features extracted strictly from v0 annotations (T02)."""

    image_id: str
    v0_id: str
    feature_version: str
    num_boxes: int
    conf_min: float | None
    conf_mean: float | None
    small_box_ratio: float
    invalid_box_count: int
    duplicate_pair_count: int
    flag_e_empty: int  # 0 or 1
    flag_l_low_conf: int  # 0 or 1
    flag_m_small_box: int  # 0 or 1
    flag_d_dense: int  # 0 or 1
    flag_q_quality_or_dup: int  # 0 or 1
    missing_signals: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    def to_numeric_vector(self) -> list[float]:
        """Fixed-order numeric vector for Logistic Regression Critic (T13)."""
        return [
            float(self.num_boxes),
            float(self.conf_min if self.conf_min is not None else -1.0),
            float(self.conf_mean if self.conf_mean is not None else -1.0),
            float(self.small_box_ratio),
            float(self.invalid_box_count),
            float(self.duplicate_pair_count),
            float(self.flag_e_empty),
            float(self.flag_l_low_conf),
            float(self.flag_m_small_box),
            float(self.flag_d_dense),
            float(self.flag_q_quality_or_dup),
            1.0 if self.missing_signals else 0.0,
        ]


@dataclass(frozen=True)
class CriticScoreResult:
    """Critic ranking score for one v0 snapshot (T03 / T13).

    IMPORTANT: score_type is ALWAYS 'ranking_score' (0..100). Never calibrated probability.
    """

    image_id: str
    v0_id: str
    critic_version: str
    feature_version: str
    config_hash: str
    score: float  # 0.0 .. 100.0
    score_type: ScoreType = "ranking_score"
    risk_flags: dict[str, int] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    features: dict[str, Any] = field(default_factory=dict)
    missing_signals: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PoolCandidate:
    """Candidate image eligible for selection in an Active Learning round (T04)."""

    image_id: str
    v0_id: str
    score: float
    split: str
    is_verified: bool = False
    has_open_review: bool = False
    reasons: list[str] = field(default_factory=list)
    critic_score_id: str | None = None


@dataclass(frozen=True)
class SelectionItem:
    """One selected image within a LearningRound."""

    image_id: str
    v0_id: str
    rank: int  # 1-based
    selection_source: SelectionSource
    score: float
    reasons: list[str] = field(default_factory=list)
    critic_score_id: str | None = None


@dataclass(frozen=True)
class SelectionResult:
    """Output of budget-constrained top-risk + seeded audit sampler (T04)."""

    budget_b: int
    seed: int
    eligible_pool_size: int
    selected_count: int
    top_risk_count: int
    audit_count: int
    items: list[SelectionItem] = field(default_factory=list)


@dataclass(frozen=True)
class ErrorLabelResult:
    """Binary v0 error label y from 1-to-1 greedy IoU>=0.5 matching against VERIFIED (T10)."""

    v0_id: str
    verified_version_id: str
    label_rule_version: str
    y: int  # 0 (all matched / both empty) or 1 (any unmatched box)
    matched_count: int
    unmatched_v0_count: int
    unmatched_verified_count: int
    error_types: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class FeedbackSample:
    """One verified feedback row used in train/cal snapshots for Critic retraining (T12/T13)."""

    image_id: str
    v0_id: str
    split: str  # MUST be 'train' or 'calibration'/'cal' — NEVER 'test'
    source_group: str | None
    y: int  # 0 or 1
    feature_vector: list[float]
    heuristic_score: float = 0.0


@dataclass(frozen=True)
class TrainGateResult:
    """Result of Data Gate + Calibration Activation Gate evaluation (T12/T13)."""

    data_gate_passed: bool
    activation_gate_passed: bool
    reason: str
    train_total: int
    train_pos: int
    train_neg: int
    cal_total: int
    cal_pos: int
    cal_neg: int
    candidate_pr_auc: float | None = None
    active_pr_auc: float | None = None
    candidate_yield_at_b: float | None = None
    active_yield_at_b: float | None = None
    cal_budget_b: int = 10
    cal_seed: int = 42


@dataclass(frozen=True)
class TrainedModelArtifact:
    """Serialized Logistic Regression Critic artifact + metrics returned by trainer (T13)."""

    version_id: str
    model_type: str  # 'logistic_regression'
    feature_version: str
    config_hash: str
    artifact_bytes: bytes
    artifact_hash: str
    gate_result: TrainGateResult
    model_params: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Protocols implemented by agent-1 (ai_engine.active_learning) & consumed by agent-3
# ---------------------------------------------------------------------------
@runtime_checkable
class FeatureExtractorProtocol(Protocol):
    def extract_features(
        self,
        item: ImageV0Input,
        config: dict[str, Any] | None = None,
    ) -> FeatureVector: ...


@runtime_checkable
class CriticScorerProtocol(Protocol):
    def score_image(
        self,
        features: FeatureVector,
        config: dict[str, Any] | None = None,
        critic_version: str = HEURISTIC_VERSION_ID,
    ) -> CriticScoreResult: ...


@runtime_checkable
class BudgetSamplerProtocol(Protocol):
    def select_batch(
        self,
        candidates: list[PoolCandidate],
        budget_b: int,
        seed: int,
        config: dict[str, Any] | None = None,
    ) -> SelectionResult: ...


@runtime_checkable
class ErrorLabelerProtocol(Protocol):
    def compute_error_label(
        self,
        v0_id: str,
        verified_version_id: str,
        v0_boxes: list[BoxInput],
        verified_boxes: list[BoxInput],
        iou_threshold: float = 0.50,
    ) -> ErrorLabelResult: ...


@runtime_checkable
class CriticTrainerProtocol(Protocol):
    def train_and_evaluate(
        self,
        train_samples: list[FeedbackSample],
        cal_samples: list[FeedbackSample],
        active_scorer: Any | None = None,
        config: dict[str, Any] | None = None,
        candidate_version_id: str | None = None,
    ) -> TrainedModelArtifact | None: ...
