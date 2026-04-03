#!/bin/bash
# =============================================================================
# ZVec Docker Server - Entrypoint Script
# =============================================================================

set -e

echo "Starting ZVec Server..."
echo "  Data Root: ${ZVEC_DATA_ROOT}"
echo "  REST Port: ${ZVEC_PORT}"
echo "  gRPC Port: ${ZVEC_GRPC_PORT}"
echo "  Log Level: ${ZVEC_LOG_LEVEL}"
echo "  Workers: ${ZVEC_WORKERS}"

# Validate workers setting
if [ "${ZVEC_WORKERS}" -gt 1 ]; then
    echo "WARNING: ZVEC_WORKERS > 1 is not supported in threaded mode."
    echo "  The server uses in-memory collection registry with threading locks."
    echo "  For multi-worker deployment, use an external load balancer."
    echo "  Setting ZVEC_WORKERS=1 for safety."
    export ZVEC_WORKERS=1
fi

# Create data root if it doesn't exist
mkdir -p "${ZVEC_DATA_ROOT}"

# Set signal handlers for graceful shutdown
cleanup() {
    echo "Received shutdown signal, cleaning up..."
    # Note: In production, you may want to flush collections here
    exit 0
}

trap cleanup SIGTERM SIGINT

# Start uvicorn server
exec uvicorn \
    server.app:app \
    --host "${ZVEC_HOST}" \
    --port "${ZVEC_PORT}" \
    --workers "${ZVEC_WORKERS}" \
    --log-level "${ZVEC_LOG_LEVEL}" \
    --timeout-keep-alive 5
