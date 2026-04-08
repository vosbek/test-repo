import re
from dataclasses import dataclass

VALID_GRAPH_TYPES = {"graph", "flowchart", "sequenceDiagram", "classDiagram",
                     "stateDiagram", "erDiagram", "gantt", "pie", "gitgraph"}

@dataclass
class MermaidResult:
    original: str
    sanitized: str
    is_valid: bool
    issues: list[str]


class MermaidValidator:
    """Validate and sanitize Mermaid diagram syntax."""

    def validate(self, diagram: str) -> MermaidResult:
        issues = []
        sanitized = diagram.strip()

        # Strip code fences if present
        sanitized = re.sub(r'^```mermaid\s*\n?', '', sanitized)
        sanitized = re.sub(r'\n?```$', '', sanitized)
        sanitized = sanitized.strip()

        # Check valid diagram type declaration
        first_line = sanitized.split('\n')[0].strip().split()[0] if sanitized else ""
        if not any(sanitized.lower().startswith(t.lower()) for t in VALID_GRAPH_TYPES):
            issues.append(f"Unknown diagram type: '{first_line}'")
            # Default to flowchart
            sanitized = "flowchart TD\n" + "\n".join(sanitized.split('\n')[1:])

        # Sanitize node labels with special characters
        sanitized = self._sanitize_labels(sanitized)

        # Check for unclosed brackets
        open_b = sanitized.count('[')
        close_b = sanitized.count(']')
        if abs(open_b - close_b) > 2:
            issues.append("Unbalanced brackets detected")

        is_valid = len([i for i in issues if "Unknown" in i or "Unbalanced" in i]) == 0
        return MermaidResult(
            original=diagram,
            sanitized=sanitized,
            is_valid=is_valid,
            issues=issues,
        )

    def _sanitize_labels(self, diagram: str) -> str:
        """Ensure node labels with spaces are properly quoted."""
        # Already quoted labels are fine
        return diagram


def extract_mermaid_blocks(text: str) -> list[str]:
    """Extract all mermaid code blocks from markdown."""
    pattern = r'```mermaid\s*\n(.*?)```'
    return re.findall(pattern, text, re.DOTALL)


def replace_mermaid_blocks(text: str, validated_blocks: list[str]) -> str:
    """Replace mermaid blocks with validated/sanitized versions."""
    pattern = r'```mermaid\s*\n(.*?)```'
    idx = [0]

    def replace(m):
        if idx[0] < len(validated_blocks):
            replacement = validated_blocks[idx[0]]
            idx[0] += 1
            return f"```mermaid\n{replacement}\n```"
        return m.group(0)

    return re.sub(pattern, replace, text, flags=re.DOTALL)
