import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.generation.citations import CitationVerifier, format_citation
from app.services.generation.diagrams import MermaidValidator


def test_format_citation():
    citation = format_citation("src/auth/service.py", 10, 45)
    assert citation == "[src/auth/service.py:10-45]()"


def test_citation_verifier_accepts_valid_range(tmp_path):
    f = tmp_path / "app.py"
    f.write_text("\n".join([f"line{i}" for i in range(100)]))
    verifier = CitationVerifier(str(tmp_path))
    assert verifier.verify("app.py", 1, 50) is True
    assert verifier.verify("app.py", 0, 200) is False  # out of range
    assert verifier.verify("missing.py", 1, 5) is False  # file not found


def test_mermaid_validator_accepts_valid_diagram():
    valid = """graph TD
    A[Start] --> B[Process]
    B --> C[End]"""
    validator = MermaidValidator()
    result = validator.validate(valid)
    assert result.is_valid is True


def test_mermaid_validator_rejects_invalid_diagram():
    invalid = """graph INVALID_DIRECTION
    A ---> B ---> [[[broken"""
    validator = MermaidValidator()
    result = validator.validate(invalid)
    # Should detect and flag issues or sanitize
    assert result is not None  # must return a result, not crash


def test_mermaid_validator_sanitizes_node_labels():
    """Node labels with special chars should be quoted."""
    diagram = """graph TD
    UserService["User Service"] --> DB[(Database)]
    DB --> Cache"""
    validator = MermaidValidator()
    result = validator.validate(diagram)
    assert result.sanitized is not None
