import pytest
from pathlib import Path
from app.services.ingestion.scanner import FileScanner, CodeFile, detect_language
from app.services.ingestion.chunker import SemanticChunker, Chunk
from app.services.ingestion.cloner import parse_repo_url


# --- detect_language tests ---

def test_detect_language_python():
    assert detect_language("app.py") == "python"

def test_detect_language_typescript():
    assert detect_language("index.ts") == "typescript"
    assert detect_language("Component.tsx") == "typescript"

def test_detect_language_java():
    assert detect_language("Main.java") == "java"

def test_detect_language_go():
    assert detect_language("server.go") == "go"

def test_detect_language_markdown():
    assert detect_language("README.md") == "markdown"

def test_detect_language_dockerfile():
    assert detect_language("Dockerfile") == "dockerfile"

def test_detect_language_unknown_returns_none():
    assert detect_language("binary.xyz") is None
    assert detect_language("file.bin") is None


# --- parse_repo_url tests ---

def test_parse_repo_url_standard():
    owner, repo, url = parse_repo_url("https://github.com/anthropics/anthropic-sdk-python")
    assert owner == "anthropics"
    assert repo == "anthropic-sdk-python"
    assert url == "https://github.com/anthropics/anthropic-sdk-python.git"

def test_parse_repo_url_with_git_suffix():
    owner, repo, url = parse_repo_url("https://github.com/owner/repo.git")
    assert repo == "repo"

def test_parse_repo_url_no_scheme():
    owner, repo, url = parse_repo_url("github.com/owner/myrepo")
    assert owner == "owner"
    assert repo == "myrepo"

def test_parse_repo_url_invalid():
    with pytest.raises(ValueError):
        parse_repo_url("https://github.com/onlyone")


# --- FileScanner tests ---

def test_scanner_finds_python_files(tmp_path):
    (tmp_path / "main.py").write_text("def hello(): pass")
    (tmp_path / "utils.py").write_text("x = 1")
    scanner = FileScanner(str(tmp_path))
    files = scanner.scan()
    paths = [f.path for f in files]
    assert any("main.py" in p for p in paths)
    assert any("utils.py" in p for p in paths)

def test_scanner_excludes_node_modules(tmp_path):
    (tmp_path / "index.js").write_text("const x = 1;")
    nm = tmp_path / "node_modules"
    nm.mkdir()
    (nm / "lib.js").write_text("module.exports = {}")
    scanner = FileScanner(str(tmp_path))
    files = scanner.scan()
    paths = [f.path for f in files]
    assert not any("node_modules" in p for p in paths)
    assert any("index.js" in p for p in paths)

def test_scanner_excludes_hidden_dirs(tmp_path):
    (tmp_path / "app.py").write_text("pass")
    hidden = tmp_path / ".hidden"
    hidden.mkdir()
    (hidden / "secret.py").write_text("pass")
    scanner = FileScanner(str(tmp_path))
    files = scanner.scan()
    paths = [f.path for f in files]
    assert not any(".hidden" in p for p in paths)

def test_scanner_skips_empty_files(tmp_path):
    (tmp_path / "blank.py").write_text("")
    (tmp_path / "nonempty.py").write_text("x = 1")
    scanner = FileScanner(str(tmp_path))
    files = scanner.scan()
    paths = [f.path for f in files]
    assert not any("blank.py" in p for p in paths)
    assert any("nonempty.py" in p for p in paths)

def test_scanner_detects_language(tmp_path):
    (tmp_path / "app.py").write_text("pass")
    (tmp_path / "server.ts").write_text("const x: number = 1;")
    scanner = FileScanner(str(tmp_path))
    files = scanner.scan()
    py_file = next(f for f in files if f.path.endswith(".py"))
    ts_file = next(f for f in files if f.path.endswith(".ts"))
    assert py_file.language == "python"
    assert ts_file.language == "typescript"

def test_scanner_uses_forward_slashes(tmp_path):
    subdir = tmp_path / "src"
    subdir.mkdir()
    (subdir / "app.py").write_text("pass")
    scanner = FileScanner(str(tmp_path))
    files = scanner.scan()
    for f in files:
        assert "\\" not in f.path


# --- SemanticChunker tests ---

def test_chunker_produces_chunks(tmp_path):
    code = "\n".join([f"line_{i} = {i}" for i in range(50)])
    chunker = SemanticChunker(max_tokens=100)
    chunks = chunker.chunk_text(code, "test.py", "python")
    assert len(chunks) >= 1

def test_chunker_preserves_line_numbers():
    code = "\n".join([f"x_{i} = {i}" for i in range(1, 21)])
    chunker = SemanticChunker(max_tokens=80)
    chunks = chunker.chunk_text(code, "file.py", "python")
    # First chunk starts at line 1
    assert chunks[0].line_start == 1
    # All content covered
    all_text = " ".join(c.text for c in chunks)
    assert "x_1" in all_text
    assert "x_20" in all_text

def test_chunker_metadata_correct():
    code = "def foo():\n    return 1\n\ndef bar():\n    return 2\n"
    chunker = SemanticChunker(max_tokens=500)
    chunks = chunker.chunk_text(code, "app.py", "python")
    assert len(chunks) >= 1
    for chunk in chunks:
        assert chunk.file_path == "app.py"
        assert chunk.language == "python"
        assert chunk.line_start >= 1
        assert chunk.line_end >= chunk.line_start
        assert len(chunk.text) > 0
        assert chunk.token_count > 0

def test_chunker_single_chunk_for_small_file():
    code = "x = 1\ny = 2\n"
    chunker = SemanticChunker(max_tokens=500)
    chunks = chunker.chunk_text(code, "small.py")
    assert len(chunks) == 1
    assert chunks[0].line_start == 1
    assert chunks[0].line_end == 2

def test_chunker_empty_file():
    chunker = SemanticChunker(max_tokens=400)
    chunks = chunker.chunk_text("", "empty.py")
    assert chunks == []
