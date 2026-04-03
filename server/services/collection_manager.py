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
import os
import threading
from typing import Any, Optional

import zvec
from zvec import (
    Collection,
    CollectionOption,
    CollectionSchema,
    DataType,
    Doc,
    FieldSchema,
    VectorSchema,
)

from ..config import config
from ..exceptions import (
    CollectionAlreadyExistsError,
    CollectionNotFoundError,
    InternalServerError,
    ValidationError,
)

logger = logging.getLogger(__name__)


class CollectionManager:
    """Manages ZVec collections with thread-safe locking.

    This class provides a registry of open collections with per-collection
    locking to ensure thread-safe access. Collections are created/opened
    on-demand and stored in memory.

    Attributes:
        data_root: Root directory for collection storage.
        allow_path_opening: Whether to allow opening collections by path.

    """

    def __init__(
        self,
        data_root: Optional[str] = None,
        allow_path_opening: bool = False,
    ):
        self._collections: dict[str, Collection] = {}
        self._locks: dict[str, threading.Lock] = {}
        self._lock = threading.Lock()
        self.data_root = data_root or config.data_root
        self.allow_path_opening = allow_path_opening or config.allow_path_opening

    def _get_lock(self, name: str) -> threading.Lock:
        """Get or create a lock for a collection.

        Args:
            name: Collection name.

        Returns:
            threading.Lock: Lock for the collection.

        """
        with self._lock:
            if name not in self._locks:
                self._locks[name] = threading.Lock()
            return self._locks[name]

    def _get_collection_path(self, name: str) -> str:
        """Get the filesystem path for a collection.

        Args:
            name: Collection name.

        Returns:
            str: Full path to the collection directory.

        """
        return os.path.join(self.data_root, name)

    def create_collection(
        self,
        name: str,
        fields: list[dict[str, Any]],
        vectors: list[dict[str, Any]],
    ) -> Collection:
        """Create a new collection.

        Args:
            name: Collection name.
            fields: List of field schemas.
            vectors: List of vector schemas.

        Returns:
            Collection: The created collection.

        Raises:
            CollectionAlreadyExistsError: If collection already exists.
            ValidationError: If schema is invalid.

        """
        with self._get_lock(name):
            if name in self._collections:
                raise CollectionAlreadyExistsError(name)

            try:
                field_schemas = self._build_field_schemas(fields)
                vector_schemas = self._build_vector_schemas(vectors)

                schema = CollectionSchema(
                    name=name,
                    fields=field_schemas,
                    vectors=vector_schemas,
                )

                collection_path = self._get_collection_path(name)
                os.makedirs(collection_path, exist_ok=True)

                collection = zvec.create_and_open(collection_path, schema)

                with self._lock:
                    self._collections[name] = collection

                logger.info("Created collection '%s' at %s", name, collection_path)
                return collection

            except (ValueError, TypeError) as e:
                raise ValidationError(str(e)) from e
            except Exception as e:
                raise InternalServerError(str(e)) from e

    def get_collection(self, name: str) -> Collection:
        """Get an existing collection.

        Args:
            name: Collection name.

        Returns:
            Collection: The collection.

        Raises:
            CollectionNotFoundError: If collection does not exist.

        """
        with self._lock:
            if name not in self._collections:
                raise CollectionNotFoundError(name)
            return self._collections[name]

    def open_collection(self, name: str) -> Collection:
        """Open an existing collection.

        Args:
            name: Collection name.

        Returns:
            Collection: The opened collection.

        Raises:
            CollectionNotFoundError: If collection does not exist.
            CollectionAlreadyExistsError: If collection is already open.

        """
        with self._get_lock(name):
            with self._lock:
                if name in self._collections:
                    raise CollectionAlreadyExistsError(name)

            collection_path = self._get_collection_path(name)

            if not os.path.exists(collection_path):
                raise CollectionNotFoundError(name)

            try:
                collection = zvec.open(collection_path)

                with self._lock:
                    self._collections[name] = collection

                logger.info("Opened collection '%s' from %s", name, collection_path)
                return collection

            except Exception as e:
                raise InternalServerError(str(e)) from e

    def open_collection_by_path(self, path: str) -> Collection:
        """Open a collection by filesystem path.

        Args:
            path: Full path to the collection directory.

        Returns:
            Collection: The opened collection.

        Raises:
            ValidationError: If path opening is not allowed.
            CollectionNotFoundError: If collection does not exist.
            CollectionAlreadyExistsError: If collection is already open.

        """
        if not self.allow_path_opening:
            raise ValidationError(
                "Opening collections by path is not allowed. "
                "Set ZVEC_ALLOW_PATH_OPENING=true to enable."
            )

        name = os.path.basename(os.path.normpath(path))

        with self._get_lock(name):
            with self._lock:
                if name in self._collections:
                    raise CollectionAlreadyExistsError(name)

            if not os.path.exists(path):
                raise CollectionNotFoundError(name)

            try:
                collection = zvec.open(path)

                with self._lock:
                    self._collections[name] = collection

                logger.info("Opened collection '%s' from path %s", name, path)
                return collection

            except Exception as e:
                raise InternalServerError(str(e)) from e

    def delete_collection(self, name: str) -> None:
        """Delete a collection.

        Args:
            name: Collection name.

        Raises:
            CollectionNotFoundError: If collection does not exist.

        """
        with self._get_lock(name):
            with self._lock:
                if name not in self._collections:
                    raise CollectionNotFoundError(name)

            collection = self._collections[name]
            collection_path = collection.path

            try:
                collection.destroy()

                with self._lock:
                    del self._collections[name]

                if os.path.exists(collection_path):
                    import shutil
                    shutil.rmtree(collection_path, ignore_errors=True)

                logger.info("Deleted collection '%s'", name)

            except Exception as e:
                raise InternalServerError(str(e)) from e

    def list_collections(self) -> list[str]:
        """List all open collections.

        Returns:
            list[str]: List of collection names.

        """
        with self._lock:
            return list(self._collections.keys())

    def get_collection_info(self, name: str) -> dict[str, Any]:
        """Get information about a collection.

        Args:
            name: Collection name.

        Returns:
            dict: Collection information including schema and stats.

        Raises:
            CollectionNotFoundError: If collection does not exist.

        """
        collection = self.get_collection(name)

        return {
            "name": collection.schema.name,
            "path": collection.path,
            "fields": [field.__dict__() for field in collection.schema.fields],
            "vectors": [vector.__dict__() for vector in collection.schema.vectors],
            "stats": {
                "doc_count": collection.stats.doc_count,
                "index_count": collection.stats.index_count,
            },
        }

    def _build_field_schemas(
        self, fields: list[dict[str, Any]]
    ) -> list[FieldSchema]:
        """Build field schemas from request data.

        Args:
            fields: List of field definitions.

        Returns:
            list[FieldSchema]: List of field schemas.

        """
        result = []
        for field in fields:
            data_type = DataType[field["data_type"]]
            schema = FieldSchema(
                name=field["name"],
                data_type=data_type,
                nullable=field.get("nullable", False),
            )
            result.append(schema)
        return result

    def _build_vector_schemas(
        self, vectors: list[dict[str, Any]]
    ) -> list[VectorSchema]:
        """Build vector schemas from request data.

        Args:
            vectors: List of vector definitions.

        Returns:
            list[VectorSchema]: List of vector schemas.

        """
        from zvec.model.param import FlatIndexParam, HnswIndexParam

        result = []
        for vector in vectors:
            data_type = DataType[vector["data_type"]]
            dimension = vector.get("dimension", 0)

            index_param = None
            if vector.get("index_param"):
                ip = vector["index_param"]
                index_type = ip.get("type", "FLAT").upper()
                if index_type == "HNSW":
                    index_param = HnswIndexParam(
                        ef_construction=ip.get("ef_construction", 200),
                        m=ip.get("m", 16),
                    )
                else:
                    index_param = FlatIndexParam()

            schema = VectorSchema(
                name=vector["name"],
                data_type=data_type,
                dimension=dimension,
                index_param=index_param,
            )
            result.append(schema)
        return result


collection_manager = CollectionManager()
