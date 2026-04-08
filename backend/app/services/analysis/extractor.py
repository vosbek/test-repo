from dataclasses import dataclass, field
from typing import Optional
import re
import logging

logger = logging.getLogger(__name__)


@dataclass
class Entity:
    name: str
    kind: str          # class | function | method | import | variable | interface
    file_path: str
    line_start: int
    line_end: int
    docstring: str = ""
    signature: str = ""
    parent: Optional[str] = None  # enclosing class name


@dataclass
class Relationship:
    from_entity: str
    to_entity: str
    kind: str   # imports | calls | extends | implements | uses


class EntityExtractor:
    """Extract entities from source code using tree-sitter where available,
    falling back to regex patterns for unsupported languages."""

    def extract(self, source: str, file_path: str, language: str) -> list[Entity]:
        try:
            from app.services.analysis.ast_parser import ASTParser
            parser = ASTParser()
            tree = parser.parse(source, language)
            if tree and language in ("python", "javascript", "typescript", "java", "go", "rust"):
                return self._extract_from_tree(tree, source, file_path, language)
        except Exception as e:
            logger.debug(f"AST extraction failed, using regex: {e}")

        return self._extract_regex(source, file_path, language)

    def _extract_from_tree(self, tree, source: str, file_path: str, language: str) -> list[Entity]:
        entities = []
        lines = source.splitlines()

        def get_text(node) -> str:
            return source[node.start_byte:node.end_byte]

        def get_line(node) -> int:
            return node.start_point[0] + 1

        def get_end_line(node) -> int:
            return node.end_point[0] + 1

        def extract_docstring(node, src_lines: list[str]) -> str:
            # Look for first string literal in body
            for child in node.children:
                if child.type in ("block", "class_body", "declaration_list"):
                    for grandchild in child.children:
                        if grandchild.type in ("expression_statement", "string"):
                            text = get_text(grandchild).strip().strip('"\'').strip('"""').strip("'''")
                            if len(text) > 5:
                                return text[:200]
            return ""

        def walk(node, parent_class: Optional[str] = None):
            if language == "python":
                if node.type == "class_definition":
                    name_node = node.child_by_field_name("name")
                    if name_node:
                        name = get_text(name_node)
                        entities.append(Entity(
                            name=name, kind="class",
                            file_path=file_path,
                            line_start=get_line(node),
                            line_end=get_end_line(node),
                            docstring=extract_docstring(node, lines),
                        ))
                        for child in node.children:
                            walk(child, parent_class=name)
                        return

                elif node.type == "function_definition":
                    name_node = node.child_by_field_name("name")
                    if name_node:
                        name = get_text(name_node)
                        kind = "method" if parent_class else "function"
                        params_node = node.child_by_field_name("parameters")
                        sig = f"{name}({get_text(params_node) if params_node else ''})"
                        entities.append(Entity(
                            name=name, kind=kind,
                            file_path=file_path,
                            line_start=get_line(node),
                            line_end=get_end_line(node),
                            signature=sig,
                            parent=parent_class,
                        ))

                elif node.type == "import_statement":
                    entities.append(Entity(
                        name=get_text(node).strip(),
                        kind="import",
                        file_path=file_path,
                        line_start=get_line(node),
                        line_end=get_end_line(node),
                    ))

                elif node.type == "import_from_statement":
                    entities.append(Entity(
                        name=get_text(node).strip(),
                        kind="import",
                        file_path=file_path,
                        line_start=get_line(node),
                        line_end=get_end_line(node),
                    ))

            for child in node.children:
                walk(child, parent_class=parent_class)

        walk(tree.root_node)
        return entities

    def _extract_regex(self, source: str, file_path: str, language: str) -> list[Entity]:
        """Regex fallback for languages without tree-sitter support."""
        entities = []
        lines = source.splitlines()

        patterns = {
            "class": [
                (r"^class\s+(\w+)", "python"),
                (r"^(?:export\s+)?(?:abstract\s+)?class\s+(\w+)", "js"),
                (r"^(?:public\s+)?(?:abstract\s+)?class\s+(\w+)", "java"),
                (r"^type\s+(\w+)\s+struct", "go"),
            ],
            "function": [
                (r"^def\s+(\w+)", "python"),
                (r"^(?:export\s+)?(?:async\s+)?function\s+(\w+)", "js"),
                (r"^(?:public|private|protected)?\s+\w+\s+(\w+)\s*\(", "java"),
                (r"^func\s+(?:\(\w+\s+\*?\w+\)\s+)?(\w+)", "go"),
            ],
        }

        for i, line in enumerate(lines, start=1):
            stripped = line.strip()
            for kind, pats in patterns.items():
                for pat, _ in pats:
                    m = re.match(pat, stripped)
                    if m:
                        entities.append(Entity(
                            name=m.group(1),
                            kind=kind,
                            file_path=file_path,
                            line_start=i,
                            line_end=i,
                        ))
                        break

        return entities
