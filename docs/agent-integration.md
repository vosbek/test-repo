# Agent Integration

DeepWiki exposes an MCP (Model Context Protocol) server so AI agents can access wiki generation and code Q&A programmatically.

## Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "deepwiki": {
      "command": "python",
      "args": ["/path/to/deepwiki/mcp-server/server.py"]
    }
  }
}
```

On Windows, use forward slashes in the path (or raw strings). Example:
```json
"args": ["C:/devl/workspace/deepwiki/mcp-server/server.py"]
```

Restart Claude Desktop after updating the config. You should see "deepwiki" listed under "Tools" in the app.

## Available MCP Tools

### `submit_repo`

Submit a GitHub repo for wiki generation.

**Input:**
```json
{
  "repo_url": "https://github.com/owner/repo",
  "token": "optional-github-token"
}
```

**Output:**
```json
{
  "job_id": "uuid-returned",
  "status": "queued"
}
```

### `get_job_status`

Poll until `status` is `"done"` or `"failed"`.

**Input:**
```json
{
  "job_id": "uuid-from-submit_repo"
}
```

**Output:**
```json
{
  "status": "processing|done|failed",
  "progress": 0.75,
  "error": "null or error message"
}
```

### `get_wiki`

Get the complete generated wiki (all pages + metadata).

**Input:**
```json
{
  "owner": "tiangolo",
  "repo": "fastapi"
}
```

**Output:**
```json
{
  "title": "FastAPI",
  "description": "Modern Python web framework...",
  "pages": [
    {
      "slug": "overview",
      "title": "Overview",
      "content": "# Overview\n\n..."
    }
  ],
  "graph": { "nodes": [...], "edges": [...] }
}
```

### `get_wiki_page`

Get one section by slug (e.g. `"overview"`, `"authentication-system"`).

**Input:**
```json
{
  "owner": "tiangolo",
  "repo": "fastapi",
  "slug": "authentication-system"
}
```

**Output:**
```json
{
  "slug": "authentication-system",
  "title": "Authentication System",
  "content": "# Authentication System\n\n..."
}
```

### `chat_with_repo`

Ask a question about a repo, get a cited answer.

**Input:**
```json
{
  "owner": "tiangolo",
  "repo": "fastapi",
  "question": "How does dependency injection work?"
}
```

**Output:**
```json
{
  "answer": "Dependency injection in FastAPI...",
  "citations": [
    {
      "file": "app/dependencies.py",
      "lines": "42-58",
      "snippet": "..."
    }
  ]
}
```

## Example agent workflow

```
1. submit_repo("https://github.com/owner/repo") 
   → job_id = "abc-123"

2. get_job_status("abc-123") 
   → wait until status = "done"

3. get_wiki("owner", "repo") 
   → full wiki with all pages + graph

4. chat_with_repo("owner", "repo", "How does X work?") 
   → cited answer
```

## Environment setup

The MCP server reads from the same `.env` file as the backend:

```bash
export ANTHROPIC_API_KEY="sk-..."
export OPENAI_API_KEY="sk-..."
# or AWS credentials for Bedrock
```

Ensure the backend is running before using the MCP server (it makes HTTP calls to `http://localhost:8000/api/...`).

## Debugging

Check that the MCP server is reachable:

```bash
python mcp-server/server.py --health
```

View Claude Desktop logs:
- **macOS:** `~/Library/Logs/Claude/`
- **Windows:** `%APPDATA%\Claude\logs\`

Look for errors mentioning "deepwiki" or "mcp".
