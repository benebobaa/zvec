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
from concurrent import futures
from typing import Any

import grpc

logger = logging.getLogger(__name__)


class ZvecServicer:
    """gRPC service implementation for ZVec.

    This class implements the ZvecService defined in zvec.proto.

    """

    def __init__(self, collection_manager: Any):
        self._collection_manager = collection_manager

    def Health(self, request: Any, context: Any) -> Any:
        """Handle health check.

        Args:
            request: HealthRequest.
            context: gRPC context.

        Returns:
            HealthResponse: Health status.

        """
        from .proto import zvec_pb2, zvec_pb2_grpc

        return zvec_pb2.HealthResponse(
            status="healthy",
            version="0.3.0",
        )

    def CreateCollection(
        self, request: Any, context: Any
    ) -> Any:
        """Handle collection creation.

        Args:
            request: CreateCollectionRequest.
            context: gRPC context.

        Returns:
            CollectionResponse: Created collection info.

        """
        from .proto import zvec_pb2, zvec_pb2_grpc

        fields = [
            {
                "name": f.name,
                "data_type": f.data_type,
                "nullable": f.nullable,
            }
            for f in request.fields
        ]

        vectors = [
            {
                "name": v.name,
                "data_type": v.data_type,
                "dimension": v.dimension,
                "index_param": (
                    {"type": v.index_param.type}
                    if v.HasField("index_param") else None
                ),
            }
            for v in request.vectors
        ]

        collection = self._collection_manager.create_collection(
            name=request.name,
            fields=fields,
            vectors=vectors,
        )

        return zvec_pb2.CollectionResponse(
            name=collection.schema.name,
            path=collection.path,
        )

    def GetCollection(self, request: Any, context: Any) -> Any:
        """Handle get collection request.

        Args:
            request: GetCollectionRequest.
            context: gRPC context.

        Returns:
            CollectionInfo: Collection information.

        """
        from .proto import zvec_pb2, zvec_pb2_grpc

        info = self._collection_manager.get_collection_info(request.name)

        return zvec_pb2.CollectionInfo(
            name=info["name"],
            path=info["path"],
            doc_count=info["stats"]["doc_count"],
        )

    def ListCollections(self, request: Any, context: Any) -> Any:
        """Handle list collections request.

        Args:
            request: ListCollectionsRequest.
            context: gRPC context.

        Returns:
            ListCollectionsResponse: List of collection names.

        """
        from .proto import zvec_pb2, zvec_pb2_grpc

        collections = self._collection_manager.list_collections()

        return zvec_pb2.ListCollectionsResponse(collections=collections)

    def DeleteCollection(self, request: Any, context: Any) -> Any:
        """Handle delete collection request.

        Args:
            request: DeleteCollectionRequest.
            context: gRPC context.

        Returns:
            DeleteResponse: Operation status.

        """
        from .proto import zvec_pb2, zvec_pb2_grpc

        self._collection_manager.delete_collection(request.name)

        return zvec_pb2.DeleteResponse(status="ok")

    def InsertDocs(self, request: Any, context: Any) -> Any:
        """Handle document insertion.

        Args:
            request: InsertDocsRequest.
            context: gRPC context.

        Returns:
            InsertResponse: Operation status.

        """
        from .proto import zvec_pb2, zvec_pb2_grpc

        collection = self._collection_manager.get_collection(request.collection)

        lock = self._collection_manager._get_lock(request.collection)
        with lock:
            collection.insert(request.documents)

        return zvec_pb2.InsertResponse(status="ok")

    def UpsertDocs(self, request: Any, context: Any) -> Any:
        """Handle document upsert.

        Args:
            request: UpsertDocsRequest.
            context: gRPC context.

        Returns:
            UpsertResponse: Operation status.

        """
        from .proto import zvec_pb2, zvec_pb2_grpc

        collection = self._collection_manager.get_collection(request.collection)

        lock = self._collection_manager._get_lock(request.collection)
        with lock:
            collection.upsert(request.documents)

        return zvec_pb2.UpsertResponse(status="ok")

    def DeleteDoc(self, request: Any, context: Any) -> Any:
        """Handle document deletion.

        Args:
            request: DeleteDocRequest.
            context: gRPC context.

        Returns:
            DeleteResponse: Operation status.

        """
        from .proto import zvec_pb2, zvec_pb2_grpc

        collection = self._collection_manager.get_collection(request.collection)

        lock = self._collection_manager._get_lock(request.collection)
        with lock:
            collection.delete(request.doc_id)

        return zvec_pb2.DeleteResponse(status="ok")

    def GetDoc(self, request: Any, context: Any) -> Any:
        """Handle get document request.

        Args:
            request: GetDocRequest.
            context: gRPC context.

        Returns:
            DocResponse: Document data.

        """
        from .proto import zvec_pb2, zvec_pb2_grpc

        collection = self._collection_manager.get_collection(request.collection)

        lock = self._collection_manager._get_lock(request.collection)
        with lock:
            results = collection.fetch([request.doc_id])

        if request.doc_id not in results:
            context.abort(grpc.StatusCode.NOT_FOUND, "Document not found")

        doc = results[request.doc_id]

        return zvec_pb2.DocResponse(
            id=doc.id,
            score=doc.score or 0.0,
        )

    def Query(self, request: Any, context: Any) -> Any:
        """Handle query request.

        Args:
            request: QueryRequest.
            context: gRPC context.

        Returns:
            QueryResponse: Query results.

        """
        from .proto import zvec_pb2, zvec_pb2_grpc
        from zvec.model.param.vector_query import VectorQuery

        collection = self._collection_manager.get_collection(request.collection)

        vector_queries = [
            VectorQuery(
                field_name=vq.field_name,
                id=vq.doc_id if vq.doc_id else None,
                vector=list(vq.vector) if vq.vector else None,
            )
            for vq in request.vectors
        ]

        lock = self._collection_manager._get_lock(request.collection)
        with lock:
            results = collection.query(
                vectors=vector_queries,
                topk=request.topk,
                filter=request.filter if request.filter else None,
                output_fields=list(request.output_fields)
                if request.output_fields else None,
                include_vector=request.include_vector,
            )

        return zvec_pb2.QueryResponse(
            results=[
                zvec_pb2.DocResponse(
                    id=doc.id,
                    score=doc.score or 0.0,
                )
                for doc in results
            ]
        )


def serve(
    collection_manager: Any,
    port: int = 8001,
) -> None:
    """Start the gRPC server.

    Args:
        collection_manager: Collection manager instance.
        port: Port to listen on.

    """
    from .proto import zvec_pb2_grpc

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    zvec_pb2_grpc.add_ZvecServiceServicer_to_server(
        ZvecServicer(collection_manager), server
    )
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    logger.info("gRPC server started on port %d", port)
    server.wait_for_termination()
