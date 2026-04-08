# DeepWiki Enterprise

**Enterprise-grade wiki generation for any GitHub repository.** DeepWiki analyzes your codebase using AST parsing, builds a knowledge graph, and generates a deep, conceptually-organized wiki with verified citations and Mermaid diagrams — not a file-by-file dump.

## Features

- **Concept-organized wiki** — 10-16 sections organized by architectural concept, not by file
- **95% citation accuracy** — Every `[file.py:1-50]()` citation verified (file exists, lines in range)
- **Mermaid diagrams** — Auto-generated flowchart/sequence/class diagrams, syntax-validated
- **Knowledge graph** — D3.js interactive visualization of code entities and relationships
- **Chat with code** — RAG-based streaming chat with inline citations
- **GitHub wiki export** — Push generated wiki directly to GitHub wiki via git
- **MCP server** — Expose DeepWiki tools to AI agents (Claude, Cursor, etc.)
- **AWS Bedrock & Anthropic** — Pluggable LLM providers, Bedrock-first

## Quick Start

### With Docker

```bash
cp .env.example .env
# Edit .env with your API keys
docker-compose up -d
```

Open http://localhost:3000

### Local Development

**Backend:**
```bash
cd backend
pip install -e ".[dev]"
cp ../.env.example ../.env  # edit with your keys
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

## Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_PROVIDER` | `anthropic` or `bedrock` | `anthropic` |
| `ANTHROPIC_API_KEY` | Anthropic API key | — |
| `ANTHROPIC_MODEL` | Claude model | `claude-opus-4-6` |
| `EMBEDDING_PROVIDER` | `bedrock` or `openai` | `openai` |
| `OPENAI_API_KEY` | OpenAI API key (for embeddings) | — |
| `AWS_ACCESS_KEY_ID` | AWS credentials (Bedrock) | — |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key | — |
| `AWS_REGION` | AWS region | `us-east-1` |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path | `./data/chroma` |
| `REPOS_DIR` | Cloned repos path | `./data/repos` |
| `DB_PATH` | SQLite DB path | `./data/deepwiki.db` |

## Architecture

```
GitHub Repo URL
    ↓
[1] Clone (git --depth=1)
    ↓
[2] Scan files (40+ languages, exclude node_modules/.git/etc)
    ↓
[3] AST Analysis (tree-sitter: Python/JS/TS/Java/Go/Rust)
    → Entities: classes, functions, methods, imports + line numbers
    ↓
[4] Knowledge Graph (NetworkX DiGraph)
    → Nodes: code entities  Edges: containment, imports
    ↓
[5] Semantic Chunking + Embedding (ChromaDB, cosine similarity)
    ↓
[6] LLM Pipeline (multi-pass):
    → Architecture synthesis
    → TOC planning (10-16 conceptual sections)
    → Page generation per section (retrieved context + graph)
    → Citation verification (file + line range)
    → Mermaid validation
    ↓
[7] Wiki stored in SQLite, served via FastAPI
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/repos` | Submit repo for wiki generation |
| `GET` | `/api/repos/{job_id}` | Check job status |
| `GET` | `/api/wiki/{owner}/{repo}` | Get full wiki |
| `GET` | `/api/wiki/{owner}/{repo}/page/{slug}` | Get specific page |
| `GET` | `/api/wiki/{owner}/{repo}/graph` | Get knowledge graph |
| `POST` | `/api/chat` | Chat with codebase (SSE) |

## MCP Server

Add to your Claude Desktop or Cursor config:

```json
{
  "mcpServers": {
    "deepwiki": {
      "command": "python",
      "args": ["mcp-server/server.py"],
      "env": {}
    }
  }
}
```

Available tools: `submit_repo`, `get_job_status`, `get_wiki`, `get_wiki_page`, `chat_with_repo`

## Testing

```bash
# Backend unit + integration tests
cd backend && pytest tests/unit/ tests/integration/ -v

# Citation accuracy tests specifically
cd backend && pytest tests/unit/test_citations_accuracy.py -v

# Smoke tests (requires running backend)
cd backend && pytest tests/smoke/ -v

# E2E (requires running frontend at :3000)
cd frontend && npx playwright test
```

## Project Structure

```
deepwiki/
├── backend/
│   ├── app/
│   │   ├── llm/          # Anthropic + Bedrock clients, factory
│   │   ├── services/
│   │   │   ├── ingestion/   # Cloner, scanner, chunker
│   │   │   ├── analysis/    # AST parser, entity extractor, knowledge graph, pipeline
│   │   │   ├── generation/  # Planner, writer, citations, Mermaid validator
│   │   │   ├── vectorstore/ # ChromaDB wrapper
│   │   │   └── publisher/   # GitHub wiki publisher
│   │   ├── routers/      # FastAPI routes
│   │   ├── models/       # Pydantic models
│   │   ├── jobs/         # Background pipeline
│   │   └── db/           # SQLite store
│   └── tests/
├── frontend/             # Next.js 15, D3.js, Mermaid.js
├── mcp-server/           # MCP JSON-RPC server
└── docs/                 # Architecture, getting started, configuration
```
