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
"""Tests for server collection endpoints.

These tests require the zvec package to be installed/built.
Run with: pytest python/tests/test_server/test_collections.py -v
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

    # Add the project root to sys.path to import server
    project_root = Path(__file__).parent.parent.parent.parent
    sys.path.insert(0, str(project_root))

    # Set environment variable for test data root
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
            "name": "test_collection",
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
    assert response.status_code == 200, f"Failed to create collection: {response.text}"

    yield response.json()

    client.delete("/collections/test_collection")


class TestHealth:
    """Tests for health check endpoint."""

    def test_health_check(self, client):
        """Test that health endpoint returns healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestCollections:
    """Tests for collection endpoints."""

    def test_create_collection(self, client):
        """Test creating a collection."""
        response = client.post(
            "/collections",
            json={
                "name": "test_create",
                "fields": [
                    {"name": "id", "data_type": "INT64"},
                    {"name": "title", "data_type": "STRING"},
                ],
                "vectors": [
                    {
                        "name": "embedding",
                        "data_type": "VECTOR_FP32",
                        "dimension": 128,
                    }
                ],
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "test_create"
        assert "path" in data
        assert len(data["fields"]) == 2
        assert len(data["vectors"]) == 1

        client.delete("/collections/test_create")

    def test_create_duplicate_collection(self, client, test_collection):
        """Test that creating a duplicate collection returns error."""
        response = client.post(
            "/collections",
            json={
                "name": "test_collection",
                "vectors": [
                    {
                        "name": "embedding",
                        "data_type": "VECTOR_FP32",
                        "dimension": 4,
                    }
                ],
            },
        )
        assert response.status_code == 409

    def test_list_collections(self, client, test_collection):
        """Test listing collections."""
        response = client.get("/collections")
        assert response.status_code == 200
        data = response.json()
        assert "test_collection" in data["collections"]

    def test_get_collection(self, client, test_collection):
        """Test getting collection info."""
        response = client.get("/collections/test_collection")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "test_collection"

    def test_get_nonexistent_collection(self, client):
        """Test getting a nonexistent collection returns 404."""
        response = client.get("/collections/nonexistent")
        assert response.status_code == 404

    def test_delete_collection(self, client):
        """Test deleting a collection."""
        client.post(
            "/collections",
            json={
                "name": "to_delete",
                "vectors": [
                    {
                        "name": "embedding",
                        "data_type": "VECTOR_FP32",
                        "dimension": 4,
                    }
                ],
            },
        )

        response = client.delete("/collections/to_delete")
        assert response.status_code == 200

        response = client.get("/collections/to_delete")
        assert response.status_code == 404


class TestFlush:
    """Tests for flush endpoint."""

    def test_flush_collection(self, client, test_collection):
        """Test flushing a collection."""
        response = client.post("/collections/test_collection/flush")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
