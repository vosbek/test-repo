"""MCP server exposing DeepWiki to AI agents via JSON-RPC stdio."""
import asyncio
import json
import sys
import httpx
from typing import Any

API_BASE = "http://localhost:8000"

TOOLS = [
    {
        "name": "submit_repo",
        "description": "Submit a GitHub repo URL to generate a wiki. Returns job_id to track progress.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_url": {"type": "string", "description": "GitHub repo URL (e.g. https://github.com/owner/repo)"},
                "token": {"type": "string", "description": "Optional GitHub token for private repos"},
            },
            "required": ["repo_url"],
        },
    },
    {
        "name": "get_job_status",
        "description": "Check the status of a wiki generation job. Poll until status is 'done' or 'failed'.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "job_id": {"type": "string", "description": "Job ID returned by submit_repo"},
            },
            "required": ["job_id"],
        },
    },
    {
        "name": "get_wiki",
        "description": "Get the full wiki for a repo. Returns all pages with content, sections, and citations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string", "description": "GitHub repo owner"},
                "repo": {"type": "string", "description": "GitHub repo name"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_wiki_page",
        "description": "Get a specific wiki page by slug. More efficient than get_wiki when you need one section.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "slug": {"type": "string", "description": "Page slug (e.g. 'overview', 'architecture')"},
            },
            "required": ["owner", "repo", "slug"],
        },
    },
    {
        "name": "chat_with_repo",
        "description": "Ask a question about a repository's codebase. Returns an answer with inline citations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "question": {"type": "string", "description": "Question about the codebase"},
            },
            "required": ["owner", "repo", "question"],
        },
    },
]


async def handle_request(request: dict) -> dict:
    method = request.get("method", "")
    params = request.get("params", {})
    req_id = request.get("id")

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "deepwiki-mcp", "version": "1.0.0"},
            },
        }

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": TOOLS},
        }

    if method == "tools/call":
        tool_name = params.get("name")
        args = params.get("arguments", {})
        return await _call_tool(req_id, tool_name, args)

    # notifications/initialized and other notifications — no response needed
    if method.startswith("notifications/"):
        return {}

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


async def _call_tool(req_id: Any, tool_name: str, args: dict) -> dict:
    async with httpx.AsyncClient(timeout=120) as client:
        try:
            if tool_name == "submit_repo":
                resp = await client.post(f"{API_BASE}/api/repos", json=args)
                data = resp.json()

            elif tool_name == "get_job_status":
                resp = await client.get(f"{API_BASE}/api/repos/{args['job_id']}")
                data = resp.json()

            elif tool_name == "get_wiki":
                resp = await client.get(f"{API_BASE}/api/wiki/{args['owner']}/{args['repo']}")
                data = resp.json()

            elif tool_name == "get_wiki_page":
                resp = await client.get(
                    f"{API_BASE}/api/wiki/{args['owner']}/{args['repo']}/page/{args['slug']}"
                )
                data = resp.json()

            elif tool_name == "chat_with_repo":
                # Chat endpoint returns SSE — collect the stream
                resp = await client.post(
                    f"{API_BASE}/api/chat",
                    json={
                        "owner": args["owner"],
                        "repo": args["repo"],
                        "message": args["question"],
                        "history": [],
                    },
                )
                text = ""
                for line in resp.text.split("\n"):
                    if line.startswith("data: ") and line[6:].strip() != "[DONE]":
                        try:
                            text += json.loads(line[6:]).get("text", "")
                        except Exception:
                            pass
                data = {"answer": text}

            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"},
                }

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data, indent=2)}]
                },
            }

        except httpx.ConnectError:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32603,
                    "message": "Cannot connect to DeepWiki API. Ensure backend is running at http://localhost:8000.",
                },
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32603, "message": str(e)},
            }


async def main():
    """Read JSON-RPC requests from stdin, write responses to stdout."""
    loop = asyncio.get_running_loop()
    while True:
        try:
            line = await loop.run_in_executor(None, sys.stdin.readline)
        except (EOFError, KeyboardInterrupt):
            break
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = await handle_request(request)
            if response:  # Skip empty responses (notifications)
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()
        except json.JSONDecodeError:
            sys.stdout.write(
                json.dumps({"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}}) + "\n"
            )
            sys.stdout.flush()
        except Exception as e:
            sys.stdout.write(
                json.dumps({"jsonrpc": "2.0", "error": {"code": -32603, "message": str(e)}}) + "\n"
            )
            sys.stdout.flush()


if __name__ == "__main__":
    asyncio.run(main())
