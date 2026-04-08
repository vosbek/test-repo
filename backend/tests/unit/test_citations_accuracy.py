"""Tests ensuring citations are accurate - file:line verified."""
import pytest
from pathlib import Path
from app.services.generation.citations import CitationVerifier, format_citation


@pytest.fixture
def repo_with_files(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "auth.py").write_text(
        "\n".join([f"# line {i}" for i in range(1, 101)])
    )
    (tmp_path / "README.md").write_text(
        "\n".join([f"line {i}" for i in range(1, 51)])
    )
    return str(tmp_path)


def test_valid_citation_accepted(repo_with_files):
    v = CitationVerifier(repo_with_files)
    assert v.verify("src/auth.py", 1, 50) is True
    assert v.verify("src/auth.py", 50, 100) is True


def test_out_of_range_citation_rejected(repo_with_files):
    v = CitationVerifier(repo_with_files)
    assert v.verify("src/auth.py", 1, 200) is False  # file has 100 lines
    assert v.verify("src/auth.py", 0, 10) is False   # line 0 invalid


def test_nonexistent_file_rejected(repo_with_files):
    v = CitationVerifier(repo_with_files)
    assert v.verify("src/doesnotexist.py", 1, 10) is False


def test_extract_and_verify_cleans_invalid(repo_with_files):
    v = CitationVerifier(repo_with_files)
    text = "Valid: [src/auth.py:1-50]() and invalid: [src/fake.py:1-10]() and also [src/auth.py:1-999]()"
    cleaned, verifications = v.extract_and_verify(text)
    valid_cites = [c for c in verifications if c.is_valid]
    invalid_cites = [c for c in verifications if not c.is_valid]
    assert len(valid_cites) == 1
    assert len(invalid_cites) == 2
    assert "[src/auth.py:1-50]()" in cleaned
    assert "[src/fake.py:1-10]()" not in cleaned


def test_format_citation_correct():
    assert format_citation("app/main.py", 10, 45) == "[app/main.py:10-45]()"


def test_citation_caches_line_counts(repo_with_files):
    """Verify caching: reading same file twice doesn't re-read disk."""
    v = CitationVerifier(repo_with_files)
    v.verify("src/auth.py", 1, 10)
    v.verify("src/auth.py", 20, 30)
    # Both should use cache
    assert "src/auth.py" in v._line_cache
    assert v._line_cache["src/auth.py"] == 100


def test_same_start_end_line_is_valid(repo_with_files):
    """Single line citation is valid."""
    v = CitationVerifier(repo_with_files)
    assert v.verify("src/auth.py", 5, 5) is True
