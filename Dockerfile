# GIKI Nexus: one image serving the FastAPI backend and the built React frontend.

# --- Stage 1: build the frontend -------------------------------------------
FROM node:20-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# --- Stage 2: Python runtime -------------------------------------------------
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    # SQLite DB and processed datasets live on a volume so they survive restarts
    DATABASE_URL=sqlite:////data/teammates.db

WORKDIR /app
COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY backend/ backend/
COPY scripts/ scripts/
COPY GIKI_Nexus_dataset/ GIKI_Nexus_dataset/
COPY data/sample/ data/sample/
COPY frontend/standalone_dashboard.html frontend/index.html frontend/
COPY --from=frontend /app/frontend/dist frontend/dist

# Run as an unprivileged user; /data holds the database
RUN useradd --create-home --uid 1000 nexus \
    && mkdir -p /data data/processed data/raw \
    && chown -R nexus:nexus /data data
USER nexus

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"

CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
