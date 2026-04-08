import re
from dataclasses import dataclass
from pathlib import Path


def format_citation(file_path: str, line_start: int, line_end: int) -> str:
    """Format as deepwiki.org style: [path/file.py:1-50]()"""
    return f"[{file_path}:{line_start}-{line_end}]()"


@dataclass
class CitationVerification:
    file_path: str
    line_start: int
    line_end: int
    is_valid: bool
    reason: str = ""


class CitationVerifier:
    """Verify every citation actually exists in the repo before including it."""

    def __init__(self, repo_root: str):
        self.root = Path(repo_root)
        self._line_cache: dict[str, int] = {}

    def _get_line_count(self, rel_path: str) -> int | None:
        if rel_path in self._line_cache:
            return self._line_cache[rel_path]
        abs_path = self.root / rel_path
        if not abs_path.exists():
            return None
        count = sum(1 for _ in abs_path.open(encoding="utf-8", errors="ignore"))
        self._line_cache[rel_path] = count
        return count

    def verify(self, file_path: str, line_start: int, line_end: int) -> bool:
        line_count = self._get_line_count(file_path)
        if line_count is None:
            return False
        if line_start < 1 or line_end < line_start:
            return False
        if line_end > line_count:
            return False
        return True

    def extract_and_verify(self, text: str) -> tuple[str, list[CitationVerification]]:
        """Find all citations in markdown text, verify each, remove invalid ones."""
        pattern = r'\[([^\]]+):(\d+)-(\d+)\]\(\)'
        verifications = []

        def check(m):
            path, start, end = m.group(1), int(m.group(2)), int(m.group(3))
            ok = self.verify(path, start, end)
            verifications.append(CitationVerification(path, start, end, ok))
            return m.group(0) if ok else f"`{path}`"  # degrade gracefully

        cleaned = re.sub(pattern, check, text)
        return cleaned, verifications
