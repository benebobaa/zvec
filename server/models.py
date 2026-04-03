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

from pydantic import BaseModel, Field, field_validator

MAX_COLLECTION_NAME_LENGTH = 256
MAX_FIELD_NAME_LENGTH = 128
MAX_DOCUMENTS_PER_REQUEST = 1000
MAX_VECTOR_DIMENSION = 65536
MAX_TOPK = 10000
MAX_FETCH_IDS = 1000
MAX_ID_LENGTH = 1024


class FieldSchemaRequest(BaseModel):
    """Schema definition for a scalar field.

    Attributes:
        name: Name of the field.
        data_type: Data type of the field (INT32, INT64, UINT32, UINT64, FLOAT,
            DOUBLE, STRING, BOOL, ARRAY_INT32, ARRAY_INT64, ARRAY_UINT32,
            ARRAY_UINT64, ARRAY_FLOAT, ARRAY_DOUBLE, ARRAY_STRING, ARRAY_BOOL).
        nullable: Whether the field can be null.
        index_param: Optional invert index parameters.

    """

    name: str = Field(..., min_length=1, max_length=MAX_FIELD_NAME_LENGTH)
    data_type: str
    nullable: bool = False
    index_param: Optional[dict[str, Any]] = None

    @field_validator("data_type")
    @classmethod
    def validate_data_type(cls, v: str) -> str:
        valid_types = {
            "INT32", "INT64", "UINT32", "UINT64", "FLOAT",
            "DOUBLE", "STRING", "BOOL",
            "ARRAY_INT32", "ARRAY_INT64", "ARRAY_UINT32", "ARRAY_UINT64",
            "ARRAY_FLOAT", "ARRAY_DOUBLE", "ARRAY_STRING", "ARRAY_BOOL",
        }
        if v not in valid_types:
            raise ValueError(f"Invalid data_type: {v}. Must be one of {valid_types}")
        return v


class VectorSchemaRequest(BaseModel):
    """Schema definition for a vector field.

    Attributes:
        name: Name of the vector field.
        data_type: Vector data type (VECTOR_FP16, VECTOR_FP32, VECTOR_FP64,
            VECTOR_INT8, SPARSE_VECTOR_FP16, SPARSE_VECTOR_FP32).
        dimension: Dimension of the vector. Required for dense vectors.
        index_param: Optional index parameters (HNSW, IVF, FLAT).

    """

    name: str = Field(..., min_length=1, max_length=MAX_FIELD_NAME_LENGTH)
    data_type: str
    dimension: int = Field(default=0, ge=0, le=MAX_VECTOR_DIMENSION)
    index_param: Optional[dict[str, Any]] = None

    @field_validator("data_type")
    @classmethod
    def validate_data_type(cls, v: str) -> str:
        valid_types = {
            "VECTOR_FP16", "VECTOR_FP32", "VECTOR_FP64",
            "VECTOR_INT8", "SPARSE_VECTOR_FP16", "SPARSE_VECTOR_FP32",
        }
        if v not in valid_types:
            raise ValueError(f"Invalid data_type: {v}. Must be one of {valid_types}")
        return v


class CreateCollectionRequest(BaseModel):
    """Request to create a new collection.

    Attributes:
        name: Name of the collection.
        fields: List of scalar field schemas.
        vectors: List of vector field schemas.

    """

    name: str = Field(..., min_length=1, max_length=MAX_COLLECTION_NAME_LENGTH)
    fields: list[FieldSchemaRequest] = Field(default_factory=list, max_length=100)
    vectors: list[VectorSchemaRequest] = Field(default_factory=list, max_length=100)


class CollectionInfoResponse(BaseModel):
    """Response containing collection information.

    Attributes:
        name: Collection name.
        path: Path to the collection on disk.
        fields: List of field schemas.
        vectors: List of vector schemas.
        stats: Collection statistics.

    """

    name: str
    path: str
    fields: list[dict[str, Any]]
    vectors: list[dict[str, Any]]
    stats: dict[str, Any]


class CollectionListResponse(BaseModel):
    """Response containing list of collections.

    Attributes:
        collections: List of collection names.

    """

    collections: list[str]


class DocumentInput(BaseModel):
    """Input document for insert/upsert operations.

    Attributes:
        id: Unique document ID.
        fields: Scalar field values.
        vectors: Vector field values.

    """

    id: str = Field(..., min_length=1, max_length=MAX_ID_LENGTH)
    fields: dict[str, Any] = Field(default_factory=dict, max_length=1000)
    vectors: dict[str, Any] = Field(default_factory=dict, max_length=100)


class InsertDocumentsRequest(BaseModel):
    """Request to insert documents.

    Attributes:
        documents: List of documents to insert.

    """

    documents: list[DocumentInput] = Field(
        ...,
        min_length=1,
        max_length=MAX_DOCUMENTS_PER_REQUEST,
    )


class UpsertDocumentsRequest(BaseModel):
    """Request to upsert documents.

    Attributes:
        documents: List of documents to upsert.

    """

    documents: list[DocumentInput] = Field(
        ...,
        min_length=1,
        max_length=MAX_DOCUMENTS_PER_REQUEST,
    )


class DeleteByFilterRequest(BaseModel):
    """Request to delete documents by filter.

    Attributes:
        filter: Boolean expression to filter documents.

    """

    filter: str = Field(..., max_length=10000)


class FetchDocumentsRequest(BaseModel):
    """Request to fetch documents by IDs.

    Attributes:
        ids: List of document IDs to fetch.

    """

    ids: list[str] = Field(
        ...,
        min_length=1,
        max_length=MAX_FETCH_IDS,
    )


class DocumentResponse(BaseModel):
    """Response document.

    Attributes:
        id: Document ID.
        score: Relevance score (for query results).
        fields: Scalar field values.
        vectors: Vector field values.

    """

    id: str
    score: Optional[float] = None
    fields: dict[str, Any] = Field(default_factory=dict)
    vectors: dict[str, Any] = Field(default_factory=dict)


class InsertResponse(BaseModel):
    """Response from insert/upsert operation.

    Attributes:
        status: Operation status.

    """

    status: str


class DeleteResponse(BaseModel):
    """Response from delete operation.

    Attributes:
        status: Operation status.

    """

    status: str


class FlushResponse(BaseModel):
    """Response from flush operation.

    Attributes:
        status: Operation status.

    """

    status: str


class VectorQueryInput(BaseModel):
    """A single vector query.

    Attributes:
        field_name: Name of the vector field to query.
        id: Document ID to fetch vector from.
        vector: Explicit query vector.
        param: Optional index-specific query parameters.

    """

    field_name: str = Field(..., min_length=1, max_length=MAX_FIELD_NAME_LENGTH)
    id: Optional[str] = Field(default=None, max_length=MAX_ID_LENGTH)
    vector: Optional[list[float]] = Field(default=None, max_length=MAX_VECTOR_DIMENSION)
    param: Optional[dict[str, Any]] = None


class QueryRequest(BaseModel):
    """Request to query the collection.

    Attributes:
        vectors: One or more vector queries.
        topk: Number of nearest neighbors to return.
        filter: Optional boolean expression to pre-filter candidates.
        output_fields: Scalar fields to include in results.
        include_vector: Whether to include vector data in results.

    """

    vectors: list[VectorQueryInput] = Field(
        ...,
        min_length=1,
        max_length=100,
    )
    topk: int = Field(default=10, ge=1, le=MAX_TOPK)
    filter: Optional[str] = Field(default=None, max_length=10000)
    output_fields: Optional[list[str]] = Field(default=None, max_length=100)
    include_vector: bool = False


class QueryResponse(BaseModel):
    """Response from query operation.

    Attributes:
        results: List of matching documents.

    """

    results: list[DocumentResponse]


class HealthResponse(BaseModel):
    """Response from health check.

    Attributes:
        status: Health status.
        version: ZVec server version.

    """

    status: str
    version: str
