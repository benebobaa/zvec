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

import logging

from fastapi import APIRouter

from pydantic import BaseModel

from ..models import (
    CollectionInfoResponse,
    CollectionListResponse,
    CreateCollectionRequest,
    FlushResponse,
)
from ..services.collection_manager import collection_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/collections", tags=["collections"])


class OpenCollectionByPathRequest(BaseModel):
    """Request to open a collection by path.

    Attributes:
        path: Full filesystem path to the collection directory.

    """

    path: str


@router.post(
    "",
    response_model=CollectionInfoResponse,
    summary="Create a new collection",
)
async def create_collection(request: CreateCollectionRequest) -> CollectionInfoResponse:
    """Create a new collection with the specified schema.

    Args:
        request: Collection creation request.

    Returns:
        CollectionInfoResponse: Information about the created collection.

    """
    collection = collection_manager.create_collection(
        name=request.name,
        fields=[f.model_dump() for f in request.fields],
        vectors=[v.model_dump() for v in request.vectors],
    )

    return CollectionInfoResponse(
        name=collection.schema.name,
        path=collection.path,
        fields=[f.__dict__() for f in collection.schema.fields],
        vectors=[v.__dict__() for v in collection.schema.vectors],
        stats={
            "doc_count": collection.stats.doc_count,
            "index_count": collection.stats.index_count,
        },
    )


@router.post(
    "/open",
    response_model=CollectionInfoResponse,
    summary="Open an existing collection by path",
)
async def open_collection_by_path(
    request: OpenCollectionByPathRequest,
) -> CollectionInfoResponse:
    """Open an existing collection from a filesystem path.

    This endpoint requires ZVEC_ALLOW_PATH_OPENING=true.

    Args:
        request: Open collection request with path.

    Returns:
        CollectionInfoResponse: Information about the opened collection.

    """
    collection = collection_manager.open_collection_by_path(request.path)

    return CollectionInfoResponse(
        name=collection.schema.name,
        path=collection.path,
        fields=[f.__dict__() for f in collection.schema.fields],
        vectors=[v.__dict__() for v in collection.schema.vectors],
        stats={
            "doc_count": collection.stats.doc_count,
            "index_count": collection.stats.index_count,
        },
    )


@router.get(
    "",
    response_model=CollectionListResponse,
    summary="List all collections",
)
async def list_collections() -> CollectionListResponse:
    """List all open collections.

    Returns:
        CollectionListResponse: List of collection names.

    """
    collections = collection_manager.list_collections()
    return CollectionListResponse(collections=collections)


@router.get(
    "/{name}",
    response_model=CollectionInfoResponse,
    summary="Get collection information",
)
async def get_collection(name: str) -> CollectionInfoResponse:
    """Get information about a collection.

    Args:
        name: Collection name.

    Returns:
        CollectionInfoResponse: Information about the collection.

    """
    info = collection_manager.get_collection_info(name)
    return CollectionInfoResponse(**info)


@router.delete(
    "/{name}",
    summary="Delete a collection",
)
async def delete_collection(name: str) -> dict[str, str]:
    """Delete a collection permanently.

    Args:
        name: Collection name.

    Returns:
        dict: Status message.

    """
    collection_manager.delete_collection(name)
    return {"status": "ok"}


@router.post(
    "/{name}/flush",
    response_model=FlushResponse,
    summary="Flush collection to disk",
)
async def flush_collection(name: str) -> FlushResponse:
    """Flush all pending writes to disk.

    Args:
        name: Collection name.

    Returns:
        FlushResponse: Status of the flush operation.

    """
    collection = collection_manager.get_collection(name)
    collection.flush()
    return FlushResponse(status="ok")
