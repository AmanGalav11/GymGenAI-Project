# ── Stage 1: builder ──────────────────────────────────────
FROM python:3.13-slim AS builder

WORKDIR /app

# install deps into a prefix so we can copy cleanly
COPY backend/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ── Stage 2: runtime ──────────────────────────────────────
FROM python:3.13-slim

WORKDIR /app

# copy installed packages from builder
COPY --from=builder /install /usr/local

# copy app source
COPY backend/ .

# non-root user for security
RUN adduser --disabled-password --gecos "" appuser && chown -R appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
