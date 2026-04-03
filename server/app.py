# Copyright 2025-present the zvec project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
from __future__ import annotations

import atexit
import logging
import os
import signal
import sys
import threading
from contextlib import asynccontextmanager
from typing import Any

import zvec
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import config
from .models import HealthResponse
from .routes import collections_router, documents_router, query_router

logging.basicConfig(
    level=getattr(logging, config.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)

_grpc_server: Any = None
_grpc_thread: threading.Thread | None = None


def _start_grpc_server() -> None:
    """Start the gRPC server in a separate thread."""
    global _grpc_server

    try:
        from concurrent import futures
        import grpc

        from .grpc.proto import zvec_pb2_grpc
        from .grpc.service import ZvecServicer
        from .services.collection_manager import collection_manager

        _grpc_server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
        zvec_pb2_grpc.add_ZvecServiceServicer_to_server(
            ZvecServicer(collection_manager), _grpc_server
        )
        _grpc_server.add_insecure_port(f"[::]:{config.grpc_port}")
        _grpc_server.start()
        logger.info("gRPC server started on port %d", config.grpc_port)

        def serve_forever() -> None:
            if _grpc_server is not None:
                _grpc_server.wait_for_termination()

        atexit.register(lambda: _grpc_server.stop(grace=5) if _grpc_server else None)

    except ImportError as e:
        logger.warning("gRPC not available: %s. Install grpcio to enable.", e)
    except Exception as e:
        logger.error("Failed to start gRPC server: %s", e)


def _stop_grpc_server() -> None:
    """Stop the gRPC server gracefully."""
    global _grpc_server

    if _grpc_server is not None:
        logger.info("Stopping gRPC server...")
        _grpc_server.stop(grace=5)
        _grpc_server = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown."""
    global _grpc_thread

    logger.info("Starting ZVec server...")

    os.makedirs(config.data_root, exist_ok=True)

    zvec.init(
        log_level=zvec.LogLevel.INFO,
        log_type=zvec.LogType.CONSOLE,
    )

    _grpc_thread = threading.Thread(target=_start_grpc_server, daemon=True)
    _grpc_thread.start()

    logger.info(
        "ZVec server ready. REST: %s:%d, gRPC: %s:%d",
        config.host,
        config.port,
        config.host,
        config.grpc_port,
    )

    yield

    logger.info("ZVec server shutting down...")

    _stop_grpc_server()

    try:
        from .services.collection_manager import collection_manager

        for name in collection_manager.list_collections():
            try:
                coll = collection_manager.get_collection(name)
                logger.info("Flushing collection '%s'...", name)
                coll.flush()
            except Exception as e:
                logger.warning("Failed to flush collection '%s': %s", name, e)
    except Exception as e:
        logger.warning("Error during shutdown: %s", e)

    logger.info("ZVec server shutdown complete.")


app = FastAPI(
    title="ZVec Server",
    description="High-performance vector database server with HTTP/REST API",
    version="0.3.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Global exception handler for unhandled errors."""
    logger.error("Unhandled error: %s", exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": str(exc) if config.log_level == "debug" else "An internal error occurred",
                "details": {},
            }
        },
    )


app.include_router(collections_router, prefix="/v1")
app.include_router(documents_router, prefix="/v1")
app.include_router(query_router, prefix="/v1")


@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check() -> HealthResponse:
    """Health check endpoint.

    Returns:
        HealthResponse: Server health status.

    """
    return HealthResponse(
        status="healthy",
        version="0.3.0",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=config.host,
        port=config.port,
        log_level=config.log_level,
    )
