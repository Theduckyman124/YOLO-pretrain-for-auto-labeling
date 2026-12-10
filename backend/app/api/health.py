"""Health check & default BDD100K class_map router (A3-01)."""
from datetime import UTC, datetime

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.db.session import check_db_connection
from app.schemas.common import HealthResponse
from app.services.dataset_service import DEFAULT_BDD100K_CLASS_MAP
from app.services.storage_service import check_storage_health

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Kiểm tra kết nối Backend, PostgreSQL & MinIO Storage",
)
def health_check() -> HealthResponse | JSONResponse:
    db_ok, db_detail = check_db_connection()
    st_ok, st_detail = check_storage_health()
    all_ok = db_ok and st_ok
    payload = HealthResponse(
        status="ok" if all_ok else "degraded",
        database="connected" if db_ok else "disconnected",
        database_detail=db_detail,
        storage="connected" if st_ok else "disconnected",
        storage_detail=st_detail,
        timestamp=datetime.now(UTC),
    )
    if not all_ok:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(mode="json"),
        )
    return payload


@router.get(
    "/class-map/default",
    response_model=dict[str, str],
    summary="Lấy bảng ánh xạ 10 lớp chuẩn BDD100K mặc định",
)
def get_default_class_map() -> dict[str, str]:
    return DEFAULT_BDD100K_CLASS_MAP
