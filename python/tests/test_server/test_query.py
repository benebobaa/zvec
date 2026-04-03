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
"""Tests for server query endpoints.

These tests require the zvec package to be installed/built.
Run with: pytest python/tests/test_server/test_query.py -v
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
    """Create a test collection with documents and clean up after test."""
    response = client.post(
        "/collections",
        json={
            "name": "test_query",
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

    client.post(
        "/collections/test_query/docs",
        json={
            "documents": [
                {"id": "doc1", "vectors": {"embedding": [1.0, 0.0, 0.0, 0.0]}},
                {"id": "doc2", "vectors": {"embedding": [0.0, 1.0, 0.0, 0.0]}},
                {"id": "doc3", "vectors": {"embedding": [0.0, 0.0, 1.0, 0.0]}},
                {"id": "doc4", "vectors": {"embedding": [0.0, 0.0, 0.0, 1.0]}},
            ]
        },
    )

    yield "test_query"

    try:
        client.delete("/collections/test_query")
    except Exception:
        pass


class TestQuery:
    """Tests for query endpoint."""

    def test_basic_query(self, client, test_collection):
        """Test basic vector query."""
        response = client.post(
            f"/collections/{test_collection}/query",
            json={
                "vectors": [
                    {
                        "field_name": "embedding",
                        "vector": [1.0, 0.0, 0.0, 0.0],
                    }
                ],
                "topk": 2,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 2
        assert data["results"][0]["id"] == "doc1"

    def test_query_with_output_fields(self, client, test_collection):
        """Test query with output fields."""
        response = client.post(
            f"/collections/{test_collection}/query",
            json={
                "vectors": [
                    {
                        "field_name": "embedding",
                        "vector": [1.0, 0.0, 0.0, 0.0],
                    }
                ],
                "topk": 1,
                "output_fields": [],
            },
        )
        assert response.status_code == 200

    def test_query_multiple_vectors(self, client, test_collection):
        """Test query with multiple vectors."""
        response = client.post(
            f"/collections/{test_collection}/query",
            json={
                "vectors": [
                    {"field_name": "embedding", "vector": [1.0, 0.0, 0.0, 0.0]},
                    {"field_name": "embedding", "vector": [0.0, 1.0, 0.0, 0.0]},
                ],
                "topk": 2,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 4
