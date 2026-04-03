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

from ..models import (
    DocumentResponse,
    QueryRequest,
    QueryResponse,
    VectorQueryInput,
)
from ..services.collection_manager import collection_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/collections/{collection}/query", tags=["query"])


def _doc_to_response(doc: any) -> DocumentResponse:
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
    response_model=QueryResponse,
    summary="Query collection",
)
async def query_collection(collection: str, request: QueryRequest) -> QueryResponse:
    """Perform vector similarity search.

    Args:
        collection: Collection name.
        request: Query parameters.

    Returns:
        QueryResponse: Query results.

    """
    from zvec.model.param import HnswQueryParam, HnswRabitqQueryParam, IVFQueryParam
    from zvec.model.param.vector_query import VectorQuery

    coll = collection_manager.get_collection(collection)

    vector_queries = []
    for vq in request.vectors:
        query_param = None
        if vq.param:
            param_type = vq.param.get("type", "").upper()
            if param_type == "HNSW":
                query_param = HnswQueryParam(
                    ef=vq.param.get("ef", 50),
                    max_searches=vq.param.get("max_searches"),
                )
            elif param_type == "IVF":
                query_param = IVFQueryParam(
                    nprobe=vq.param.get("nprobe", 10),
                )
            elif param_type == "RABITQ":
                query_param = HnswRabitqQueryParam(
                    ef=vq.param.get("ef", 50),
                )

        vector_query = VectorQuery(
            field_name=vq.field_name,
            id=vq.id,
            vector=vq.vector,
            param=query_param,
        )
        vector_queries.append(vector_query)

    lock = collection_manager._get_lock(collection)
    with lock:
        results = coll.query(
            vectors=vector_queries,
            topk=request.topk,
            filter=request.filter,
            output_fields=request.output_fields,
            include_vector=request.include_vector,
        )

    return QueryResponse(
        results=[_doc_to_response(doc) for doc in results]
    )
