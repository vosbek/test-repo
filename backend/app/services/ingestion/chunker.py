from dataclasses import dataclass
from typing import Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    text: str
    file_path: str      # relative path
    line_start: int     # 1-indexed
    line_end: int       # 1-indexed, inclusive
    language: Optional[str]
    token_count: int


def _count_tokens(text: str) -> int:
    """Estimate token count. Uses tiktoken if available, else approximation."""
    try:
        import tiktoken
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except Exception:
        return len(text) // 4


class SemanticChunker:
    """
    Split code into chunks that preserve file:line metadata.
    Uses line-boundary splitting with token budget, with configurable overlap.
    """

    def __init__(self, max_tokens: int = 400, overlap_lines: int = 3):
        self.max_tokens = max_tokens
        self.overlap_lines = overlap_lines

    def chunk_text(
        self, text: str, file_path: str, language: Optional[str] = None
    ) -> list[Chunk]:
        lines = text.splitlines()
        if not lines:
            return []

        chunks: list[Chunk] = []
        current_lines: list[str] = []
        current_start = 1  # 1-indexed
        current_tokens = 0

        for i, line in enumerate(lines, start=1):
            line_tokens = _count_tokens(line + "\n")

            # If adding this line exceeds budget AND we have content, flush
            if current_tokens + line_tokens > self.max_tokens and current_lines:
                chunk_text = "\n".join(current_lines)
                chunks.append(Chunk(
                    text=chunk_text,
                    file_path=file_path,
                    line_start=current_start,
                    line_end=current_start + len(current_lines) - 1,
                    language=language,
                    token_count=current_tokens,
                ))
                # Keep overlap for context continuity
                overlap = current_lines[-self.overlap_lines:] if self.overlap_lines > 0 else []
                current_start = i - len(overlap)
                current_lines = overlap + [line]
                current_tokens = _count_tokens("\n".join(current_lines))
            else:
                current_lines.append(line)
                current_tokens += line_tokens

        # Flush remaining lines
        if current_lines:
            chunks.append(Chunk(
                text="\n".join(current_lines),
                file_path=file_path,
                line_start=current_start,
                line_end=current_start + len(current_lines) - 1,
                language=language,
                token_count=current_tokens,
            ))

        return chunks

    def chunk_file(self, abs_path: str, rel_path: str, language: Optional[str] = None) -> list[Chunk]:
        """Read a file and chunk it."""
        try:
            text = open(abs_path, encoding="utf-8", errors="ignore").read()
            return self.chunk_text(text, rel_path, language)
        except Exception as e:
            logger.warning(f"Failed to chunk {rel_path}: {e}")
            return []
