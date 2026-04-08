"""Smoke tests — verify the system is up and core endpoints respond.
Run these against a live server: pytest tests/smoke/ --smoke
"""
import pytest
import httpx

BASE = "http://localhost:8000"

pytestmark = pytest.mark.smoke


def test_health():
    try:
        resp = httpx.get(f"{BASE}/api/health", timeout=5)
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
    except httpx.ConnectError:
        pytest.skip("Server not running")


def test_invalid_repo_rejected():
    try:
        resp = httpx.post(f"{BASE}/api/repos", json={"repo_url": "not-valid"}, timeout=5)
        assert resp.status_code == 400
    except httpx.ConnectError:
        pytest.skip("Server not running")


def test_unknown_wiki_returns_404():
    try:
        resp = httpx.get(f"{BASE}/api/wiki/nobody/norepo", timeout=5)
        assert resp.status_code == 404
    except httpx.ConnectError:
        pytest.skip("Server not running")


def test_unknown_job_returns_404():
    try:
        resp = httpx.get(f"{BASE}/api/repos/00000000-0000-0000-0000-000000000000", timeout=5)
        assert resp.status_code == 404
    except httpx.ConnectError:
        pytest.skip("Server not running")
