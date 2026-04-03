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

from typing import Any, Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class ZvecException(Exception):
    """Base exception for ZVec server errors.

    Attributes:
        code: Error code string.
        message: Human-readable error message.
        details: Additional error details.

    """

    def __init__(
        self,
        code: str,
        message: str,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Convert exception to dictionary.

        Returns:
            dict: Error representation.

        """
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
            }
        }


class CollectionNotFoundError(ZvecException):
    """Raised when a collection does not exist."""

    def __init__(self, name: str):
        super().__init__(
            code="COLLECTION_NOT_FOUND",
            message=f"Collection '{name}' does not exist",
            details={"collection_name": name},
        )


class CollectionAlreadyExistsError(ZvecException):
    """Raised when attempting to create a collection that already exists."""

    def __init__(self, name: str):
        super().__init__(
            code="COLLECTION_ALREADY_EXISTS",
            message=f"Collection '{name}' already exists",
            details={"collection_name": name},
        )


class ValidationError(ZvecException):
    """Raised for request validation errors."""

    def __init__(self, message: str, details: Optional[dict[str, Any]] = None):
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            details=details,
        )


class DocumentNotFoundError(ZvecException):
    """Raised when a document does not exist."""

    def __init__(self, doc_id: str, collection: str):
        super().__init__(
            code="DOCUMENT_NOT_FOUND",
            message=f"Document '{doc_id}' not found in collection '{collection}'",
            details={"document_id": doc_id, "collection_name": collection},
        )


class InternalServerError(ZvecException):
    """Raised for internal server errors."""

    def __init__(self, message: str = "An internal error occurred"):
        super().__init__(
            code="INTERNAL_ERROR",
            message=message,
        )


def register_exception_handlers(app: FastAPI) -> None:
    """Register exception handlers with FastAPI app.

    Args:
        app: FastAPI application instance.

    """

    @app.exception_handler(ZvecException)
    async def zvec_exception_handler(
        request: Request, exc: ZvecException
    ) -> JSONResponse:
        status_code = _get_status_code(exc.code)
        return JSONResponse(status_code=status_code, content=exc.to_dict())

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": str(exc),
                    "details": {},
                }
            },
        )


def _get_status_code(code: str) -> int:
    """Map error code to HTTP status code.

    Args:
        code: Error code string.

    Returns:
        int: HTTP status code.

    """
    mapping = {
        "COLLECTION_NOT_FOUND": 404,
        "COLLECTION_ALREADY_EXISTS": 409,
        "DOCUMENT_NOT_FOUND": 404,
        "VALIDATION_ERROR": 400,
        "INTERNAL_ERROR": 500,
    }
    return mapping.get(code, 500)
