import pytest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from server import handle_request


@pytest.mark.asyncio
async def test_tools_list():
    req = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    resp = await handle_request(req)
    assert "result" in resp
    tools = resp["result"]["tools"]
    tool_names = [t["name"] for t in tools]
    assert "submit_repo" in tool_names
    assert "get_wiki" in tool_names
    assert "chat_with_repo" in tool_names
    assert "get_job_status" in tool_names
    assert "get_wiki_page" in tool_names


@pytest.mark.asyncio
async def test_initialize():
    req = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
    resp = await handle_request(req)
    assert "result" in resp
    assert resp["result"]["serverInfo"]["name"] == "deepwiki-mcp"
    assert "protocolVersion" in resp["result"]


@pytest.mark.asyncio
async def test_unknown_method():
    req = {"jsonrpc": "2.0", "id": 1, "method": "unknown/method", "params": {}}
    resp = await handle_request(req)
    assert "error" in resp
    assert resp["error"]["code"] == -32601
