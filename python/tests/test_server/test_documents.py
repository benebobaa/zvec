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
"""Tests for server document endpoints.

These tests require the zvec package to be installed/built.
Run with: pytest python/tests/test_server/test_documents.py -v
"""
from __future__ import annotations

import os
import tempfile
from typing import Generator

import pytest

# Skip all tests if zvec is not available
try:
    import zvec
except ImportError:
    zvec = None  # type: ignore[assignment]


pytestmark = pytest.mark.skipif(
    zvec is None,
    reason="zvec package not installed",
)


@pytest.fixture(scope="module")
def temp_data_dir() -> Generator[str, None, None]:
    """Create a temporary data directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture(scope="module")
def init_zvec(temp_data_dir: str) -> None:
    """Initialize zvec with the temp data directory."""
    os.makedirs(temp_data_dir, exist_ok=True)
    zvec.init(
        log_level=zvec.LogLevel.WARN,
        log_type=zvec.LogType.CONSOLE,
    )


@pytest.fixture
def client(init_zvec, temp_data_dir: str):
    """Create a test client for the FastAPI app."""
    import sys
    from pathlib import Path

    project_root = Path(__file__).parent.parent.parent.parent
    sys.path.insert(0, str(project_root))

    os.environ["ZVEC_DATA_ROOT"] = temp_data_dir

    from fastapi.testclient import TestClient
    from server.app import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def test_collection(client):
    """Create a test collection and clean up after test."""
    response = client.post(
        "/collections",
        json={
            "name": "test_docs",
            "fields": [
                {"name": "title", "data_type": "STRING"},
            ],
            "vectors": [
                {
                    "name": "embedding",
                    "data_type": "VECTOR_FP32",
                    "dimension": 4,
                }
            ],
        },
    )
    assert response.status_code == 200

    yield "test_docs"

    try:
        client.delete("/collections/test_docs")
    except Exception:
        pass


class TestInsertDocuments:
    """Tests for document insertion."""

    def test_insert_documents(self, client, test_collection):
        """Test inserting documents."""
        response = client.post(
            f"/collections/{test_collection}/docs",
            json={
                "documents": [
                    {
                        "id": "doc1",
                        "fields": {"title": "Hello World"},
                        "vectors": {"embedding": [0.1, 0.2, 0.3, 0.4]},
                    },
                    {
                        "id": "doc2",
                        "fields": {"title": "Goodbye World"},
                        "vectors": {"embedding": [0.4, 0.3, 0.2, 0.1]},
                    },
                ]
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"

    def test_insert_and_fetch(self, client, test_collection):
        """Test inserting and fetching a document."""
        client.post(
            f"/collections/{test_collection}/docs",
            json={
                "documents": [
                    {
                        "id": "doc_fetch",
                        "fields": {"title": "Fetch Test"},
                        "vectors": {"embedding": [1.0, 2.0, 3.0, 4.0]},
                    }
                ]
            },
        )

        response = client.get(f"/collections/{test_collection}/docs/doc_fetch")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "doc_fetch"
        assert data["fields"]["title"] == "Fetch Test"


class TestUpsertDocuments:
    """Tests for document upsert."""

    def test_upsert_new_document(self, client, test_collection):
        """Test upserting a new document."""
        response = client.post(
            f"/collections/{test_collection}/docs/upsert",
            json={
                "documents": [
                    {
                        "id": "upsert_doc",
                        "fields": {"title": "Upserted"},
                        "vectors": {"embedding": [0.1, 0.2, 0.3, 0.4]},
                    }
                ]
            },
        )
        assert response.status_code == 200

    def test_upsert_existing_document(self, client, test_collection):
        """Test upserting an existing document updates it."""
        client.post(
            f"/collections/{test_collection}/docs",
            json={
                "documents": [
                    {
                        "id": "upsert_doc",
                        "fields": {"title": "Original"},
                        "vectors": {"embedding": [0.1, 0.2, 0.3, 0.4]},
                    }
                ]
            },
        )

        response = client.post(
            f"/collections/{test_collection}/docs/upsert",
            json={
                "documents": [
                    {
                        "id": "upsert_doc",
                        "fields": {"title": "Updated"},
                        "vectors": {"embedding": [0.4, 0.3, 0.2, 0.1]},
                    }
                ]
            },
        )
        assert response.status_code == 200

        response = client.get(f"/collections/{test_collection}/docs/upsert_doc")
        data = response.json()
        assert data["fields"]["title"] == "Updated"


class TestDeleteDocuments:
    """Tests for document deletion."""

    def test_delete_document(self, client, test_collection):
        """Test deleting a document."""
        client.post(
            f"/collections/{test_collection}/docs",
            json={
                "documents": [
                    {
                        "id": "to_delete",
                        "fields": {"title": "Will be deleted"},
                        "vectors": {"embedding": [0.1, 0.2, 0.3, 0.4]},
                    }
                ]
            },
        )

        response = client.delete(f"/collections/{test_collection}/docs/to_delete")
        assert response.status_code == 200

        response = client.get(f"/collections/{test_collection}/docs/to_delete")
        assert response.status_code == 404

    def test_delete_by_filter(self, client, test_collection):
        """Test deleting documents by filter."""
        client.post(
            f"/collections/{test_collection}/docs",
            json={
                "documents": [
                    {
                        "id": "keep",
                        "fields": {"title": "Keep"},
                        "vectors": {"embedding": [0.1, 0.2, 0.3, 0.4]},
                    },
                    {
                        "id": "delete",
                        "fields": {"title": "Delete"},
                        "vectors": {"embedding": [0.2, 0.3, 0.4, 0.5]},
                    },
                ]
            },
        )

        response = client.post(
            f"/collections/{test_collection}/docs/delete",
            json={"filter": "title == 'Delete'"},
        )
        assert response.status_code == 200

        response = client.get(f"/collections/{test_collection}/docs/keep")
        assert response.status_code == 200

        response = client.get(f"/collections/{test_collection}/docs/delete")
        assert response.status_code == 404


class TestFetchDocuments:
    """Tests for fetching documents."""

    def test_fetch_documents(self, client, test_collection):
        """Test fetching multiple documents."""
        client.post(
            f"/collections/{test_collection}/docs",
            json={
                "documents": [
                    {
                        "id": "fetch1",
                        "fields": {"title": "A"},
                        "vectors": {"embedding": [0.1, 0.2, 0.3, 0.4]},
                    },
                    {
                        "id": "fetch2",
                        "fields": {"title": "B"},
                        "vectors": {"embedding": [0.2, 0.3, 0.4, 0.5]},
                    },
                ]
            },
        )

        response = client.post(
            f"/collections/{test_collection}/docs/fetch",
            json={"ids": ["fetch1", "fetch2"]},
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
