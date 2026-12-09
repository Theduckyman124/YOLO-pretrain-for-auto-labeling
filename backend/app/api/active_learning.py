"""Active Learning for Critic API router (/al/*) — T06 & T12."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.al_repository import ActiveLearningRepository
from app.repositories.dataset_repo import DatasetRepository
from app.schemas.active_learning import (
    ALQueueItemRead,
    ALRoundCreate,
    ALRoundRead,
    ALTrainRequest,
    ALTrainResponse,
    CriticRollbackRequest,
    CriticRollbackResponse,
    CriticVersionsListResponse,
    RoundStatus,
    SelectionReviewStatus,
    SelectionSourceType,
)
from app.services.al_round_service import (
    claim_selection_for_review,
    create_learning_round,
    get_round_queue,
    run_learning_round_worker,
)
from app.services.al_train_service import (
    list_al_benchmarks,
    list_critic_versions_and_logs,
    rollback_critic_version,
    run_critic_retrain,
)

router = APIRouter(prefix="/al", tags=["active-learning"])


# ---------------------------------------------------------------------------
# T06: Learning Rounds & Queue
# ---------------------------------------------------------------------------
@router.post(
    "/rounds",
    response_model=ALRoundRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary=(
        "Tạo vòng Active Learning mới (HTTP 202) — "
        "chấm điểm v0 & chọn top-risk + audit theo seed"
    ),
)
def create_al_round(
    payload: ALRoundCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> ALRoundRead:
    dataset = DatasetRepository(db).get_dataset(payload.dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if dataset.split == "test":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Cannot create an Active Learning round on a split='test' dataset "
                "(anti-leakage)."
            ),
        )

    rnd = create_learning_round(
        db=db,
        dataset=dataset,
        budget_b=payload.budget_b,
        seed=payload.seed,
        critic_version_id=payload.critic_version,
    )
    if payload.run_sync:
        updated = run_learning_round_worker(rnd.id, db_session=db)
        return ALRoundRead.model_validate(updated or rnd)

    background_tasks.add_task(run_learning_round_worker, rnd.id)
    return ALRoundRead.model_validate(rnd)


@router.get(
    "/rounds",
    response_model=list[ALRoundRead],
    summary="Liệt kê các vòng Active Learning",
)
def list_al_rounds(
    dataset_id: uuid.UUID | None = Query(default=None),
    round_status: RoundStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[ALRoundRead]:
    rounds = ActiveLearningRepository(db).list_rounds(
        dataset_id=dataset_id,
        status=round_status.value if round_status else None,
        limit=limit,
        offset=offset,
    )
    return [ALRoundRead.model_validate(r) for r in rounds]


@router.get(
    "/rounds/{round_id}",
    response_model=ALRoundRead,
    summary="Xem chi tiết tiến độ & chỉ số 1 vòng Active Learning",
)
def get_al_round(
    round_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ALRoundRead:
    al_repo = ActiveLearningRepository(db)
    rnd = al_repo.get_round(round_id)
    if rnd is None:
        raise HTTPException(status_code=404, detail="LearningRound not found")
    return ALRoundRead.model_validate(rnd)


@router.get(
    "/rounds/{round_id}/queue",
    response_model=list[ALQueueItemRead],
    summary=(
        "Danh sách ảnh được chọn trong vòng Active Learning "
        "(điểm ranking_score, lý do, top_risk/audit)"
    ),
)
def get_al_round_queue(
    round_id: uuid.UUID,
    selection_source: SelectionSourceType | None = Query(default=None),
    review_status: SelectionReviewStatus | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[ALQueueItemRead]:
    return get_round_queue(
        db=db,
        round_id=round_id,
        selection_source=selection_source.value if selection_source else None,
        review_status=review_status.value if review_status else None,
    )


@router.post(
    "/rounds/{round_id}/retry",
    response_model=ALRoundRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Chạy lại idempotent vòng Active Learning (không nhân bản CriticScore hay Selection)",
)
def retry_al_round(
    round_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    run_sync: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> ALRoundRead:
    al_repo = ActiveLearningRepository(db)
    rnd = al_repo.get_round(round_id)
    if rnd is None:
        raise HTTPException(status_code=404, detail="LearningRound not found")

    if run_sync:
        updated = run_learning_round_worker(rnd.id, db_session=db)
        return ALRoundRead.model_validate(updated or rnd)

    background_tasks.add_task(run_learning_round_worker, rnd.id)
    return ALRoundRead.model_validate(rnd)


@router.post(
    "/rounds/{round_id}/selections/{image_id}/claim",
    response_model=ALQueueItemRead,
    summary="Đánh dấu ảnh đang được mở duyệt (PENDING -> IN_REVIEW)",
)
def claim_al_selection(
    round_id: uuid.UUID,
    image_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ALQueueItemRead:
    return claim_selection_for_review(db=db, round_id=round_id, image_id=image_id)


# ---------------------------------------------------------------------------
# T12: Critic Retrain, Version Registry, Rollback & Benchmarks
# ---------------------------------------------------------------------------
@router.post(
    "/train",
    response_model=ALTrainResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary=(
        "Kích hoạt job học lại Critic "
        "(Logistic Regression + Data Gate + cal Gate, loại hoàn toàn test)"
    ),
)
def trigger_critic_retrain(
    payload: ALTrainRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> ALTrainResponse:
    if payload.run_sync:
        return run_critic_retrain(
            dataset_id=payload.dataset_id,
            cal_budget_b=payload.cal_budget_b,
            cal_seed=payload.cal_seed,
            actor=payload.actor,
            candidate_version_id=payload.candidate_version_id,
            db_session=db,
        )

    al_repo = ActiveLearningRepository(db)
    active = al_repo.get_active_critic_version()
    background_tasks.add_task(
        run_critic_retrain,
        payload.dataset_id,
        payload.cal_budget_b,
        payload.cal_seed,
        payload.actor,
        payload.candidate_version_id,
    )
    return ALTrainResponse(
        status="QUEUED",
        active_version_id=active.version_id if active else "heuristic_v0",
        candidate_version_id=payload.candidate_version_id,
        activated=False,
        reason="Critic retrain job queued in background.",
    )


@router.get(
    "/critic-versions",
    response_model=CriticVersionsListResponse,
    summary=(
        "Danh sách phiên bản Critic (heuristic_v0, logistic_regression), "
        "trạng thái gate & lịch sử kích hoạt/rollback"
    ),
)
def get_critic_versions(db: Session = Depends(get_db)) -> CriticVersionsListResponse:
    return list_critic_versions_and_logs(db)


@router.post(
    "/critic-versions/{version_id}/rollback",
    response_model=CriticRollbackResponse,
    summary="Rollback con trỏ active Critic về phiên bản trước (ghi log kiểm toán ROLLBACK)",
)
def post_critic_rollback(
    version_id: str,
    payload: CriticRollbackRequest,
    db: Session = Depends(get_db),
) -> CriticRollbackResponse:
    return rollback_critic_version(
        db=db,
        target_version_id=version_id,
        actor=payload.actor,
        reason=payload.reason,
    )


@router.get(
    "/benchmarks",
    summary=(
        "Đọc báo cáo benchmark Active Learning "
        "(random 5 seed / heuristic / Critic học lại; thiếu GT ghi minh bạch)"
    ),
)
def get_al_benchmarks(
    dataset_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return list_al_benchmarks(db=db, dataset_id=dataset_id)
