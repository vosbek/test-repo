import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "typescript", ".tsx": "typescript",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp",
    ".c": "c", ".h": "c",
    ".cs": "csharp",
    ".rb": "ruby",
    ".php": "php",
    ".swift": "swift",
    ".kt": "kotlin", ".kts": "kotlin",
    ".md": "markdown", ".mdx": "markdown",
    ".yaml": "yaml", ".yml": "yaml",
    ".json": "json",
    ".toml": "toml",
    ".css": "css", ".scss": "css", ".sass": "css",
    ".html": "html", ".htm": "html",
    ".sh": "bash", ".bash": "bash", ".zsh": "bash",
    ".sql": "sql",
    ".xml": "xml",
    ".tf": "terraform", ".hcl": "terraform",
    ".dockerfile": "dockerfile",
}

EXCLUDED_DIRS = frozenset({
    "node_modules", ".git", "__pycache__", ".pytest_cache",
    "dist", "build", ".next", "coverage", ".nyc_output",
    "vendor", "venv", ".venv", "env", ".env",
    "target", "out", ".gradle", ".idea", ".vscode",
    ".eggs", "*.egg-info", "htmlcov", ".tox",
    "bower_components", ".parcel-cache", ".turbo",
})

EXCLUDED_EXTENSIONS = frozenset({
    ".pyc", ".pyo", ".class", ".o", ".a", ".so", ".dll", ".dylib",
    ".lock", ".sum", ".min.js", ".min.css",
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp",
    ".pdf", ".docx", ".xlsx", ".zip", ".tar", ".gz",
    ".woff", ".woff2", ".ttf", ".eot",
})

MAX_FILE_SIZE_BYTES = 500_000  # 500KB


@dataclass
class CodeFile:
    path: str           # relative path from repo root
    abs_path: str
    language: Optional[str]
    size_bytes: int


def detect_language(filename: str) -> Optional[str]:
    name = filename.lower()
    # Special cases
    if name == "dockerfile" or name.startswith("dockerfile."):
        return "dockerfile"
    ext = Path(filename).suffix.lower()
    return LANGUAGE_MAP.get(ext)


class FileScanner:
    def __init__(self, repo_root: str):
        self.root = Path(repo_root)

    def scan(self) -> list[CodeFile]:
        results: list[CodeFile] = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            # Prune excluded dirs in-place (modifies dirnames to skip recursion)
            dirnames[:] = sorted([
                d for d in dirnames
                if d not in EXCLUDED_DIRS
                and not d.startswith(".")
                and not d.endswith(".egg-info")
            ])

            for filename in filenames:
                abs_path = Path(dirpath) / filename
                # Check extension
                ext = abs_path.suffix.lower()
                if ext in EXCLUDED_EXTENSIONS:
                    continue
                # Check file size
                try:
                    size = abs_path.stat().st_size
                except OSError:
                    continue
                if size == 0 or size > MAX_FILE_SIZE_BYTES:
                    continue
                # Get relative path
                try:
                    rel_path = str(abs_path.relative_to(self.root))
                except ValueError:
                    continue
                # Normalize path separators to forward slashes
                rel_path = rel_path.replace("\\", "/")
                lang = detect_language(filename)
                results.append(CodeFile(
                    path=rel_path,
                    abs_path=str(abs_path),
                    language=lang,
                    size_bytes=size,
                ))
        return results
