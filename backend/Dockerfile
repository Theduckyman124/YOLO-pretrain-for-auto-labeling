# M24 Backend + AI Engine Container Image (Python 3.12-slim, CPU-portable for team)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/backend \
    YOLO_CONFIG_DIR=/tmp/Ultralytics

# Runtime libraries required by OpenCV / Pillow / Ultralytics on Debian slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libgl1 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Layer 1: CPU PyTorch (cached independently so backend/requirements edits stay fast)
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip \
    && pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision

# Layer 2: Backend dependencies
COPY backend/requirements.txt /app/backend/requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r /app/backend/requirements.txt

# Layer 3: AI Engine + Repair Tools (SAHI & Grounding DINO via Transformers)
COPY ai_engine/requirements.txt /app/ai_engine/requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r /app/ai_engine/requirements.txt \
    && pip install "sahi>=0.11.18" "transformers>=4.45.0,<4.50.0"

# Copy application source (weights best-mvp.pt are mounted read-only at runtime)
COPY backend /app/backend
COPY ai_engine /app/ai_engine
COPY contracts /app/contracts

RUN mkdir -p /app/backend/storage /tmp/Ultralytics

WORKDIR /app/backend
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
