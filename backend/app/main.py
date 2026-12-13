"""FastAPI application entrypoint & Swagger UI configuration for M24 Backend (PostgreSQL)."""
from __future__ import annotations

import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from app.api import (
    active_learning,
    annotations,
    coco,
    datasets,
    health,
    jobs,
    memory,
    metrics,
    reviews,
)
from app.config import settings
from app.schemas.common import ErrorEnvelope
from app.services.job_worker import resume_interrupted_jobs

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

OPENAPI_TAGS = [
    {
        "name": "health",
        "description": "Kiểm tra kết nối PostgreSQL & bảng lớp BDD100K mặc định.",
    },
    {
        "name": "datasets",
        "description": (
            "Tạo dataset BDD100K, upload ảnh/ZIP an toàn "
            "(Pillow + SHA-256 + chặn ZIP traversal) và lọc danh sách ảnh."
        ),
    },
    {
        "name": "jobs",
        "description": (
            "Tạo Async Job (HTTP 202) với max_actions/budget_ms/audit_seed, "
            "polling tiến độ, hủy & chạy lại."
        ),
    },
    {
        "name": "annotations",
        "description": (
            "Xem ảnh gốc (/file), so sánh phiên bản nhãn v0 bất biến / v1 / VERIFIED "
            "và Agent Trace."
        ),
    },
    {
        "name": "reviews",
        "description": (
            "Hàng đợi kiểm duyệt & gửi review idempotent theo review_id "
            "(chỉ complete=true tạo VERIFIED & cập nhật MemoryStat)."
        ),
    },
    {
        "name": "memory",
        "description": (
            "Bảng kinh nghiệm MemoryStat theo 4 cờ Critic × 4 hành động "
            "(cold_prior vs observed)."
        ),
    },
    {
        "name": "coco-cvat",
        "description": (
            "Vòng lặp CVAT chuẩn: Export COCO JSON (provisional/verified/all) "
            "và Import Review ngược vào hệ thống."
        ),
    },
    {
        "name": "metrics",
        "description": (
            "Tổng hợp chỉ số vận hành (status, risk bucket, edit_rate, latency) "
            "và lưu Benchmark GT độc lập."
        ),
    },
    {
        "name": "active-learning",
        "description": (
            "Active Learning cho Critic (v2): tạo vòng chọn mẫu top-risk + audit theo seed, "
            "học lại Critic có Data Gate & cal Activation Gate, quản lý CriticVersion & rollback."
        ),
    },
]


@asynccontextmanager
async def _lifespan(_: FastAPI) -> AsyncIterator[None]:
    if not os.getenv("PYTEST_CURRENT_TEST") and os.getenv("DISABLE_JOB_AUTO_RESUME") != "1":
        resume_interrupted_jobs()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        lifespan=_lifespan,
        description=(
            "REST API cho dự án **M24: Memory-Augmented Agentic AI for Self-Correcting "
            "Object Detection Annotation** (FastAPI + PostgreSQL 16).\n\n"
            "- **Swagger UI:** `/docs`\n"
            "- **ReDoc:** `/redoc`\n"
            "- **OpenAPI JSON (cho FE sinh type/test):** `/openapi.json`"
        ),
        openapi_tags=OPENAPI_TAGS,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        swagger_ui_parameters={
            "docExpansion": "list",
            "defaultModelsExpandDepth": 1,
            "displayRequestDuration": True,
            "persistAuthorization": True,
        },
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
        envelope = ErrorEnvelope(
            error_code=f"HTTP_{exc.status_code}",
            message=str(exc.detail),
        )
        return JSONResponse(
            status_code=exc.status_code, content=envelope.model_dump(mode="json")
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        envelope = ErrorEnvelope(
            error_code="VALIDATION_ERROR",
            message="Request validation failed.",
            details={"errors": exc.errors()},
        )
        return JSONResponse(
            status_code=422, content=envelope.model_dump(mode="json")
        )

    @app.get("/", include_in_schema=False)
    def root_redirect() -> RedirectResponse:
        return RedirectResponse(url="/docs")

    app.include_router(health.router)
    app.include_router(datasets.router)
    app.include_router(jobs.router)
    app.include_router(annotations.router)
    app.include_router(reviews.router)
    app.include_router(memory.router)
    app.include_router(coco.router)
    app.include_router(metrics.router)
    app.include_router(active_learning.router)

    return app


app = create_app()
