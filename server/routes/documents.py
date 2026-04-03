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
from typing import Any

from fastapi import APIRouter

from ..exceptions import DocumentNotFoundError
from ..models import (
    DeleteByFilterRequest,
    DeleteResponse,
    DocumentResponse,
    FetchDocumentsRequest,
    InsertDocumentsRequest,
    InsertResponse,
    UpsertDocumentsRequest,
)
from ..services.collection_manager import collection_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/collections/{collection}/docs", tags=["documents"])


def _doc_to_response(doc: Any) -> DocumentResponse:
    """Convert a ZVec Doc to a DocumentResponse.

    Args:
        doc: ZVec Doc object.

    Returns:
        DocumentResponse: Response document.

    """
    return DocumentResponse(
        id=doc.id,
        score=doc.score,
        fields=doc.fields,
        vectors=doc.vectors,
    )


@router.post(
    "",
    response_model=InsertResponse,
    summary="Insert documents",
)
async def insert_documents(
    collection: str, request: InsertDocumentsRequest
) -> InsertResponse:
    """Insert documents into a collection.

    Args:
        collection: Collection name.
        request: Documents to insert.

    Returns:
        InsertResponse: Status of the operation.

    """
    from zvec import Doc as ZVecDoc

    coll = collection_manager.get_collection(collection)

    docs = [
        ZVecDoc(
            id=d.id,
            fields=d.fields,
            vectors=d.vectors,
        )
        for d in request.documents
    ]

    lock = collection_manager._get_lock(collection)
    with lock:
        coll.insert(docs)

    return InsertResponse(status="ok")


@router.post(
    "/upsert",
    response_model=InsertResponse,
    summary="Upsert documents",
)
async def upsert_documents(
    collection: str, request: UpsertDocumentsRequest
) -> InsertResponse:
    """Insert or update documents.

    Args:
        collection: Collection name.
        request: Documents to upsert.

    Returns:
        InsertResponse: Status of the operation.

    """
    from zvec import Doc as ZVecDoc

    coll = collection_manager.get_collection(collection)

    docs = [
        ZVecDoc(
            id=d.id,
            fields=d.fields,
            vectors=d.vectors,
        )
        for d in request.documents
    ]

    lock = collection_manager._get_lock(collection)
    with lock:
        coll.upsert(docs)

    return InsertResponse(status="ok")


@router.delete(
    "/{doc_id}",
    response_model=DeleteResponse,
    summary="Delete a document by ID",
)
async def delete_document(collection: str, doc_id: str) -> DeleteResponse:
    """Delete a document by ID.

    Args:
        collection: Collection name.
        doc_id: Document ID.

    Returns:
        DeleteResponse: Status of the operation.

    """
    coll = collection_manager.get_collection(collection)

    lock = collection_manager._get_lock(collection)
    with lock:
        coll.delete(doc_id)

    return DeleteResponse(status="ok")


@router.post(
    "/delete",
    response_model=DeleteResponse,
    summary="Delete documents by filter",
)
async def delete_by_filter(
    collection: str, request: DeleteByFilterRequest
) -> DeleteResponse:
    """Delete documents matching a filter expression.

    Args:
        collection: Collection name.
        request: Filter expression.

    Returns:
        DeleteResponse: Status of the operation.

    """
    coll = collection_manager.get_collection(collection)

    lock = collection_manager._get_lock(collection)
    with lock:
        coll.delete_by_filter(request.filter)

    return DeleteResponse(status="ok")


@router.get(
    "/{doc_id}",
    response_model=DocumentResponse,
    summary="Fetch a document by ID",
)
async def get_document(collection: str, doc_id: str) -> DocumentResponse:
    """Fetch a document by ID.

    Args:
        collection: Collection name.
        doc_id: Document ID.

    Returns:
        DocumentResponse: The document.

    Raises:
        DocumentNotFoundError: If document does not exist.

    """
    coll = collection_manager.get_collection(collection)

    lock = collection_manager._get_lock(collection)
    with lock:
        results = coll.fetch([doc_id])

    if doc_id not in results:
        raise DocumentNotFoundError(doc_id, collection)

    return _doc_to_response(results[doc_id])


@router.post(
    "/fetch",
    response_model=list[DocumentResponse],
    summary="Fetch documents by IDs",
)
async def fetch_documents(
    collection: str, request: FetchDocumentsRequest
) -> list[DocumentResponse]:
    """Fetch documents by IDs.

    Args:
        collection: Collection name.
        request: List of document IDs.

    Returns:
        list[DocumentResponse]: List of documents.

    """
    coll = collection_manager.get_collection(collection)

    lock = collection_manager._get_lock(collection)
    with lock:
        results = coll.fetch(request.ids)

    return [_doc_to_response(doc) for doc in results.values()]
