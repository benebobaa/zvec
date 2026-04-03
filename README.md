<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://zvec.oss-cn-hongkong.aliyuncs.com/logo/github_log_2.svg" />
    <img src="https://zvec.oss-cn-hongkong.aliyuncs.com/logo/github_logo_1.svg" width="400" alt="zvec logo" />
  </picture>
</div>

<p align="center">
  <a href="https://codecov.io/github/alibaba/zvec"><img src="https://codecov.io/github/alibaba/zvec/graph/badge.svg?token=O81CT45B66" alt="Code Coverage"/></a>
  <a href="https://github.com/alibaba/zvec/actions/workflows/01-ci-pipeline.yml"><img src="https://github.com/alibaba/zvec/actions/workflows/01-ci-pipeline.yml/badge.svg?branch=main" alt="Main"/></a>
  <a href="https://github.com/alibaba/zvec/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-blue.svg" alt="License"/></a>
  <a href="https://pypi.org/project/zvec/"><img src="https://img.shields.io/pypi/v/zvec.svg" alt="PyPI Release"/></a>
  <a href="https://pypi.org/project/zvec/"><img src="https://img.shields.io/badge/python-3.10%20~%203.14-blue.svg" alt="Python Versions"/></a>
  <a href="https://www.npmjs.com/package/@zvec/zvec"><img src="https://img.shields.io/npm/v/@zvec/zvec.svg" alt="npm Release"/></a>
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/20830" target="_blank"><img src="https://trendshift.io/api/badge/repositories/20830" alt="alibaba%2Fzvec | Trendshift" style="width: 250px; height: 55px;" width="250" height="55"/></a>
</p>

<p align="center">
  <a href="https://zvec.org/en/docs/quickstart/">🚀 <strong>Quickstart</strong> </a> |
  <a href="https://zvec.org/en/">🏠 <strong>Home</strong> </a> |
  <a href="https://zvec.org/en/docs/">📚 <strong>Docs</strong> </a> |
  <a href="https://zvec.org/en/docs/benchmarks/">📊 <strong>Benchmarks</strong> </a> |
  <a href="https://deepwiki.com/alibaba/zvec">🔎 <strong>DeepWiki</strong> </a> |
  <a href="https://discord.gg/rKddFBBu9z">🎮 <strong>Discord</strong> </a> |
  <a href="https://x.com/ZvecAI">🐦 <strong>X (Twitter)</strong> </a>
</p>

**Zvec** is an open-source, in-process vector database — lightweight, lightning-fast, and designed to embed directly into applications. Built on **Proxima** (Alibaba's battle-tested vector search engine), it delivers production-grade, low-latency, scalable similarity search with minimal setup.

> [!IMPORTANT]
> **🚀 v0.3.0 Released on April 3, 2026**
> - **New Platforms**: Initial **Windows (MSVC)** and **Android** support. Published official Windows **Python** and **Node.js** packages.
> - **Efficiency**: **RabitQ** quantization and **CPU Auto-Dispatch** for optimized SIMD execution.
> - **Ecosystem**: **C-API** for custom language bindings and **[MCP](https://github.com/zvec-ai/zvec-mcp-server) / [Skill](https://github.com/zvec-ai/zvec-agent-skills)** integration for AI Agents.
> 
> 👉 [Read the Release Notes](https://github.com/alibaba/zvec/releases/tag/v0.3.0) | [View Roadmap 📍](https://github.com/alibaba/zvec/issues/309)

## 💫 Features

- **Blazing Fast**: Searches billions of vectors in milliseconds.
- **Simple, Just Works**: [Install](#-installation) and start searching in seconds. No servers, no config, no fuss.
- **Dense + Sparse Vectors**: Work with both dense and sparse embeddings, with native support for multi-vector queries in a single call.
- **Hybrid Search**: Combine semantic similarity with structured filters for precise results.
- **Runs Anywhere**: As an in-process library, Zvec runs wherever your code runs — notebooks, servers, CLI tools, or even edge devices.

## 📦 Installation

### [Python](https://pypi.org/project/zvec/)

**Requirements**: Python 3.10 - 3.14

```bash
pip install zvec
```

### [Node.js](https://www.npmjs.com/package/@zvec/zvec)

```bash
npm install @zvec/zvec
```

### ✅ Supported Platforms

- Linux (x86_64, ARM64)
- macOS (ARM64)
- Windows (x86_64)

### 🛠️ Building from Source

If you prefer to build Zvec from source, please check the [Building from Source](https://zvec.org/en/docs/build/) guide.

## 🐳 Running as a Docker Server

Zvec can be run as a standalone HTTP/gRPC server using Docker. This is ideal for production deployments, Kubernetes, or when you need a network-accessible vector database.

### Quick Start

```bash
# Pull and run the official image
docker run -p 8000:8000 -p 8001:8001 -v ./data:/data zvec/zvec-server:latest

# Or build and run locally
docker build -t zvec/zvec-server .
docker run -p 8000:8000 -p 8001:8001 -v ./data:/data zvec/zvec-server
```

### Docker Compose (Local Development)

```yaml
services:
  zvec:
    image: zvec/zvec-server:latest
    ports:
      - "8000:8000"  # REST API
      - "8001:8001"  # gRPC
    volumes:
      - zvec-data:/data
    environment:
      - ZVEC_DATA_ROOT=/data
      - ZVEC_LOG_LEVEL=info
```

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `ZVEC_DATA_ROOT` | `/data` | Root directory for collections |
| `ZVEC_PORT` | `8000` | REST API port |
| `ZVEC_GRPC_PORT` | `8001` | gRPC port |
| `ZVEC_HOST` | `0.0.0.0` | Bind host |
| `ZVEC_LOG_LEVEL` | `info` | Log level |
| `ZVEC_WORKERS` | `1` | Uvicorn workers |

### REST API Usage

```bash
# Create a collection
curl -X POST http://localhost:8000/v1/collections \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my_collection",
    "vectors": [{"name": "embedding", "data_type": "VECTOR_FP32", "dimension": 128}]
  }'

# Insert documents
curl -X POST http://localhost:8000/v1/collections/my_collection/docs \
  -H "Content-Type: application/json" \
  -d '{
    "documents": [
      {"id": "doc1", "vectors": {"embedding": [0.1, 0.2, ...]}}
    ]
  }'

# Search
curl -X POST http://localhost:8000/v1/collections/my_collection/query \
  -H "Content-Type: application/json" \
  -d '{
    "vectors": [{"field_name": "embedding", "vector": [0.1, 0.2, ...]}],
    "topk": 10
  }'
```

### Endpoints

- `GET /health` - Health check
- `POST /v1/collections` - Create collection
- `POST /v1/collections/open` - Open existing collection by path
- `GET /v1/collections` - List collections
- `GET /v1/collections/{name}` - Get collection info
- `DELETE /v1/collections/{name}` - Delete collection
- `POST /v1/collections/{name}/flush` - Flush collection
- `POST /v1/collections/{name}/docs` - Insert documents
- `POST /v1/collections/{name}/docs/upsert` - Upsert documents
- `GET /v1/collections/{name}/docs/{id}` - Get document
- `POST /v1/collections/{name}/docs/delete` - Delete by filter
- `POST /v1/collections/{name}/docs/fetch` - Bulk fetch by IDs
- `POST /v1/collections/{name}/query` - Vector search

**Note:** Open by path requires `ZVEC_ALLOW_PATH_OPENING=true` environment variable.

Full API documentation available at `http://localhost:8000/docs`.

## ⚡ One-Minute Example

```python
import zvec

# Define collection schema
schema = zvec.CollectionSchema(
    name="example",
    vectors=zvec.VectorSchema("embedding", zvec.DataType.VECTOR_FP32, 4),
)

# Create collection
collection = zvec.create_and_open(path="./zvec_example", schema=schema)

# Insert documents
collection.insert([
    zvec.Doc(id="doc_1", vectors={"embedding": [0.1, 0.2, 0.3, 0.4]}),
    zvec.Doc(id="doc_2", vectors={"embedding": [0.2, 0.3, 0.4, 0.1]}),
])

# Search by vector similarity
results = collection.query(
    zvec.VectorQuery("embedding", vector=[0.4, 0.3, 0.3, 0.1]),
    topk=10
)

# Results: list of {'id': str, 'score': float, ...}, sorted by relevance
print(results)
```

## 📈 Performance at Scale

Zvec delivers exceptional speed and efficiency, making it ideal for demanding production workloads.

<img src="https://zvec.oss-cn-hongkong.aliyuncs.com/qps_10M.svg" width="800" alt="Zvec Performance Benchmarks" />

For detailed benchmark methodology, configurations, and complete results, please see our [Benchmarks documentation](https://zvec.org/en/docs/benchmarks/).

## 🤝 Join Our Community

<div align="center">

Stay updated and get support — scan or click:

<div align="center">

| 💬 DingTalk | 📱 WeChat | 🎮 Discord | X (Twitter) |
| :---: | :---: | :---: | :---: |
| <img src="https://zvec.oss-cn-hongkong.aliyuncs.com/qrcode/dingding.png" width="150" alt="DingTalk QR Code"/> | <img src="https://zvec.oss-cn-hongkong.aliyuncs.com/qrcode/wechat.png?v=4" width="150" alt="WeChat QR Code"/> | [![Discord](https://img.shields.io/badge/Discord-Join%20Server-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/rKddFBBu9z) | [![X (formerly Twitter) Follow](https://img.shields.io/twitter/follow/ZvecAI)](<https://x.com/ZvecAI>) |
| Scan to join | Scan to join | Click to join | Click to follow |

</div>

</div>

## ❤️ Contributing

We welcome and appreciate contributions from the community! Whether you're fixing a bug, adding a feature, or improving documentation, your help makes Zvec better for everyone.

Check out our [Contributing Guide](./CONTRIBUTING.md) to get started!
