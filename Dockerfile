# ============================================
# MPower Dockerfile - Optimized for Limited Hardware
# ============================================
# Multi-stage build for minimal image size
# Target: ~3GB image (mostly LLM model weight)
# Runtime Memory: ~4-6GB depending on model quantization
# ============================================

# Stage 1: Builder - Install dependencies
FROM python:3.11-slim-bookworm AS builder

# Avoid Python bytecode and buffering
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# Install build dependencies for llama-cpp-python compilation
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Upgrade pip first
RUN pip install --upgrade pip wheel setuptools

# Copy requirements files
COPY requirements.txt .
COPY requirements-api.txt .

# Create requirements without llama-cpp-python
RUN grep -v "llama-cpp-python" requirements.txt > requirements-base.txt || true

# Install base dependencies first (faster, cached)
RUN pip install -r requirements-base.txt && \
    pip install -r requirements-api.txt

# Install llama-cpp-python with minimal CPU build (no native opts, no SIMD issues)
ENV CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_BLAS=OFF -DGGML_CUDA=OFF -DGGML_METAL=OFF -DGGML_CPU_ARM_ARCH= "
RUN pip install llama-cpp-python==0.3.2 --no-cache-dir

# Clean up
RUN rm -rf ~/.cache/pip requirements-base.txt


# Stage 2: Runtime - Minimal production image
FROM python:3.11-slim-bookworm AS runtime

# Security: Run as non-root user
RUN useradd --create-home --shell /bin/bash appuser

# Runtime environment
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    # Limit OMP threads for CPU inference
    OMP_NUM_THREADS=4 \
    MKL_NUM_THREADS=4 \
    # Limit tokenizers parallelism
    TOKENIZERS_PARALLELISM=false \
    # App config
    APP_ENV=production \
    LOG_LEVEL=warning

WORKDIR /app

# Install minimal runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY --chown=appuser:appuser src/ ./src/
COPY --chown=appuser:appuser api/ ./api/
COPY --chown=appuser:appuser main.py .

# Create data directories
RUN mkdir -p /app/data/documents /app/data/vector_db /app/LLM_Model && \
    chown -R appuser:appuser /app/data /app/LLM_Model

# Switch to non-root user
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose API port
EXPOSE 8000

# Default command - single worker for memory efficiency
CMD ["python", "-m", "uvicorn", "api.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "1", \
     "--limit-concurrency", "10", \
     "--timeout-keep-alive", "30"]
