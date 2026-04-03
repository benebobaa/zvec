# Docker Server Support - Design Document

**Date:** 2026-04-04
**Status:** Approved
**Feature:** Add official Docker container support for ZVec as a standalone HTTP/gRPC service

---

## Overview

This design adds official Docker container support to ZVec, enabling users to run ZVec as a network-accessible standalone vector database service via HTTP/REST and gRPC APIs. The original embedded/in-process usage remains unchanged.

---

## Goals

1. **Simple deployment**: `docker run -p 8000:8000 zvec/zvec-server` should work
2. **Keep backward compatibility**: Python `pip install zvec` and embedded usage unchanged
3. **Dual protocol support**: REST (FastAPI) + gRPC for flexibility
4. **Production-ready**: Health checks, logging, configurable via environment variables
5. **Secure by default**: Non-root user, minimal image size

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Docker Container                      │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              FastAPI / Uvicorn Server                │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌───────────┐  │   │
│  │  │  REST API   │  │  gRPC API   │  │  Health   │  │   │
│  │  │  (FastAPI)  │  │ (grpcio)    │  │  /health  │  │   │
│  │  └─────────────┘  └─────────────┘  └───────────┘  │   │
│  │         │                 │                         │   │
│  │  ┌──────▼─────────────────▼──────┐                 │   │
│  │  │        API Router / Service     │                 │   │
│  │  │  ┌─────────────────────────┐  │                 │   │
│  │  │  │   Collection Manager     │  │                 │   │
│  │  │  │   (with locking)        │  │                 │   │
│  │  │  └─────────────────────────┘  │                 │   │
│  │  └──────────────────────────────┘                 │   │
│  │                  │                                │   │
│  │  ┌───────────────▼─────────────────┐              │   │
│  │  │       ZVec Python SDK          │              │   │
│  │  │  (zvec.Collection, zvec.Doc)  │              │   │
│  │  └───────────────────────────────┘              │   │
│  └──────────────────────────────────────────────────┘   │
│                     │                                     │
│  ┌─────────────────▼─────────────────────────────────┐   │
│  │              ZVec C++ Core                        │   │
│  │  (PyBind11 bindings, SIMD, HNSW, quantization)  │   │
│  └──────────────────────────────────────────────────┘   │
│                                                              │
│  /data/collections/{name}/  (persistence)                   │
└──────────────────────────────────────────────────────────────┘
```

---

## REST API Endpoints

**Base URL:** `http://{host}:{port}/v1`

### Health
| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |

### Collections
| Method | Path | Description |
|--------|------|-------------|
| POST | `/collections` | Create collection |
| GET | `/collections` | List all collections |
| GET | `/collections/{name}` | Get collection schema/stats |
| DELETE | `/collections/{name}` | Delete collection |
| POST | `/collections/{name}/flush` | Flush writes to disk |

### Documents
| Method | Path | Description |
|--------|------|-------------|
| POST | `/collections/{name}/docs` | Insert documents |
| POST | `/collections/{name}/docs/upsert` | Upsert documents |
| DELETE | `/collections/{name}/docs/{id}` | Delete by ID |
| POST | `/collections/{name}/docs/delete` | Bulk delete by filter |
| GET | `/collections/{name}/docs/{id}` | Fetch by ID |
| POST | `/collections/{name}/docs/fetch` | Bulk fetch by IDs |

### Query
| Method | Path | Description |
|--------|------|-------------|
| POST | `/collections/{name}/query` | Vector search |

---

## Request/Response Formats

### Create Collection
```json
POST /collections
{
  "name": "my_kb",
  "fields": [
    {"name": "id", "data_type": "INT64"},
    {"name": "title", "data_type": "STRING", "nullable": true}
  ],
  "vectors": [
    {
      "name": "embedding",
      "data_type": "VECTOR_FP32",
      "dimension": 128,
      "index_param": {"type": "HNSW", "ef_construction": 200, "m": 16}
    }
  ]
}
```

### Insert Documents
```json
POST /collections/{name}/docs
{
  "documents": [
    {
      "id": "doc1",
      "fields": {"title": "Hello World"},
      "vectors": {"embedding": [0.1, 0.2, ...]}
    }
  ]
}
```

### Query
```json
POST /collections/{name}/query
{
  "vectors": [
    {
      "field_name": "embedding",
      "vector": [0.1, 0.2, ...]
    }
  ],
  "topk": 10,
  "filter": "category == 'tech'",
  "output_fields": ["title"],
  "include_vector": false
}
```

### Query Response
```json
{
  "results": [
    {
      "id": "doc1",
      "score": 0.95,
      "fields": {"title": "Hello World"},
      "vectors": {"embedding": [0.1, 0.2, ...]}
    }
  ]
}
```

### Error Response
```json
{
  "error": {
    "code": "COLLECTION_NOT_FOUND",
    "message": "Collection 'my_kb' does not exist",
    "details": {}
  }
}
```

---

## Project Structure

```
zvec/
├── docker/                          # NEW: Docker support
│   ├── Dockerfile                   # Multi-stage build
│   ├── docker-compose.yml           # Local dev example
│   ├── .dockerignore
│   └── entrypoint.sh               # Container startup script
│
├── server/                          # NEW: HTTP/gRPC server
│   ├── __init__.py
│   ├── app.py                      # FastAPI application
│   ├── config.py                   # Environment variable config
│   ├── models.py                   # Pydantic request/response models
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── collections.py          # /collections endpoints
│   │   ├── documents.py            # /collections/{name}/docs endpoints
│   │   └── query.py               # /collections/{name}/query
│   ├── services/
│   │   ├── __init__.py
│   │   └── collection_manager.py  # Collection registry + locking
│   ├── grpc/                       # gRPC service
│   │   ├── __init__.py
│   │   ├── proto/
│   │   │   └── zvec.proto         # Protobuf definitions
│   │   └── service.py             # gRPC service implementation
│   └── exceptions.py               # Custom exception handlers
│
├── python/zvec/                    # Existing Python package
│   └── ...
│
└── python/tests/
    ├── test_server/                # NEW: Server integration tests
    │   ├── __init__.py
    │   ├── test_collections.py
    │   ├── test_documents.py
    │   └── test_query.py
    └── ...
```

---

## Docker Configuration

### Multi-stage Dockerfile
- **Stage 1 (Builder)**: Build zvec from source with all build dependencies
- **Stage 2 (Runtime)**: Copy only necessary artifacts to `python:3.12-slim`
- Final image size: ~250-450MB depending on build options

### Environment Variables
| Variable | Default | Description |
|----------|---------|-------------|
| `ZVEC_DATA_ROOT` | `/data` | Root directory for collections |
| `ZVEC_PORT` | `8000` | REST API port |
| `ZVEC_GRPC_PORT` | `8001` | gRPC port |
| `ZVEC_HOST` | `0.0.0.0` | Bind host |
| `ZVEC_LOG_LEVEL` | `info` | Log level (debug, info, warn, error) |
| `ZVEC_WORKERS` | `1` | Number of uvicorn workers |
| `ZVEC_ALLOW_PATH_OPENING` | `false` | Allow opening collections by path |

### Security
- Non-root user (`zvec`, uid 1000)
- Read-only root filesystem recommended for production
- No authentication in v1 (add via reverse proxy if needed)

---

## Concurrency Model

**Collection-level locking:**
- One `threading.Lock` per collection
- Different collections can be accessed in parallel
- Within a single collection: operations serialize to prevent corruption
- Multiple uvicorn workers can be used with `ZVEC_WORKERS`

---

## Error Handling

- Custom `ZvecException` base class with error codes
- FastAPI exception handlers for consistent JSON error responses
- HTTP status codes: 400 (validation), 404 (not found), 409 (conflict), 500 (server error)

---

## Success Criteria

1. `docker build -t zvec/zvec-server .` succeeds
2. Container starts and responds to `/health`
3. Basic insert + query works via HTTP (tested with curl)
4. Persistence works when mounting a volume
5. gRPC endpoint functional
6. No breaking changes to existing embedded library
7. All existing tests pass

---

## Out of Scope (v1)

- Authentication/authorization
- TLS/HTTPS
- Collection replication
- Backup/restore utilities
- Admin UI dashboard
