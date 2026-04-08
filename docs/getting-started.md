# Getting Started

## Prerequisites

- Python 3.12+
- Node.js 20+
- Git
- An API key for either Anthropic or AWS Bedrock

## Installation

### 1. Clone the repo

```bash
git clone <repo-url> deepwiki
cd deepwiki
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:
- `ANTHROPIC_API_KEY` (if using Anthropic)
- `OPENAI_API_KEY` (if using OpenAI embeddings)
- OR AWS credentials for full Bedrock setup

### 3. Start with Docker

```bash
docker-compose up -d
```

Wait for services to initialize (check logs with `docker-compose logs -f`), then open http://localhost:3000.

### 4. Start locally

**Backend:**
```bash
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

**Frontend (in another terminal):**
```bash
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

Open http://localhost:3000.

## Generating your first wiki

1. Open http://localhost:3000
2. Enter a GitHub repo URL (e.g. `https://github.com/tiangolo/fastapi`)
3. Click "Generate Wiki →"
4. Wait 3-10 minutes while the pipeline runs
5. Explore the wiki sections, knowledge graph, and chat

## Using the MCP Server

See [agent-integration.md](./agent-integration.md) for Claude Desktop configuration.

## Troubleshooting

### "Connection refused" to backend

Make sure the backend is running on port 8000:
```bash
lsof -i :8000
```

If it's not running, start it:
```bash
cd backend && uvicorn app.main:app --reload --port 8000
```

### Embedding errors (OpenAI/Bedrock)

Check that `OPENAI_API_KEY` or AWS credentials are set in `.env`:
```bash
cat .env | grep -E "OPENAI_API_KEY|AWS_"
```

### Generation hangs or fails

Check backend logs:
```bash
# If running with Docker:
docker-compose logs backend

# If running locally:
# Look at your terminal where uvicorn is running
```

Check the job status API:
```bash
curl http://localhost:8000/api/repos/{job_id}
```

## Next steps

- [Configuration Guide](./configuration.md)
- [Agent Integration](./agent-integration.md)
- [Architecture Overview](./architecture.md)
