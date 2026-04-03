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

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class ServerConfig:
    """Configuration for ZVec server.

    Attributes:
        data_root: Root directory for storing collections.
        port: REST API port.
        grpc_port: gRPC port.
        host: Host to bind to.
        log_level: Logging level.
        workers: Number of uvicorn workers.
        allow_path_opening: Whether to allow opening collections by path.

    """

    data_root: str = "/data"
    port: int = 8000
    grpc_port: int = 8001
    host: str = "0.0.0.0"
    log_level: str = "info"
    workers: int = 1
    allow_path_opening: bool = False

    @classmethod
    def from_env(cls) -> ServerConfig:
        """Create configuration from environment variables.

        Returns:
            ServerConfig: Configuration instance.

        """
        return cls(
            data_root=os.getenv("ZVEC_DATA_ROOT", "/data"),
            port=int(os.getenv("ZVEC_PORT", "8000")),
            grpc_port=int(os.getenv("ZVEC_GRPC_PORT", "8001")),
            host=os.getenv("ZVEC_HOST", "0.0.0.0"),
            log_level=os.getenv("ZVEC_LOG_LEVEL", "info"),
            workers=int(os.getenv("ZVEC_WORKERS", "1")),
            allow_path_opening=os.getenv("ZVEC_ALLOW_PATH_OPENING", "false").lower()
            in ("true", "1", "yes"),
        )


config = ServerConfig.from_env()
