# =============================================================================
# ZVec Docker Server - Multi-stage Build
# =============================================================================
# Stage 1: Builder - compiles zvec from source and generates gRPC stubs
# Stage 2: Runtime - minimal image with only runtime dependencies
# =============================================================================

# Stage 1: Builder
FROM python:3.12-slim AS builder

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    ninja-build \
    git \
    curl \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Set up working directory
WORKDIR /build

# Copy source code
COPY . .

# Install Python dependencies including grpcio-tools for proto generation
RUN pip install --user grpcio-tools

# Build zvec from source in editable mode
RUN pip install --user -e .

# Generate gRPC Python stubs from proto file
RUN python -m grpc_tools.protoc \
    -I. \
    --python_out=. \
    --grpc_python_out=. \
    server/grpc/proto/zvec.proto

# Stage 2: Runtime
FROM python:3.12-slim

# Install runtime dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    libstdc++6 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN useradd -m -u 1000 zvec && \
    mkdir -p /data /app && \
    chown zvec:zvec /data /app

WORKDIR /app

# Copy Python packages from builder
COPY --from=builder /root/.local/lib/python3.12/site-packages /app/site-packages
COPY --from=builder /build/server /app/server

# Install FastAPI and Uvicorn
RUN pip install --no-cache-dir --user \
    fastapi \
    "uvicorn[standard]" \
    pydantic

# Copy entrypoint script
COPY docker/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# Switch to non-root user
USER zvec

# Expose ports (REST=8000, gRPC=8001)
EXPOSE 8000 8001

# Default environment variables
ENV ZVEC_DATA_ROOT=/data
ENV ZVEC_PORT=8000
ENV ZVEC_GRPC_PORT=8001
ENV ZVEC_HOST=0.0.0.0
ENV ZVEC_LOG_LEVEL=info
ENV ZVEC_WORKERS=1
ENV ZVEC_ALLOW_PATH_OPENING=false
ENV PYTHONPATH=/app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
