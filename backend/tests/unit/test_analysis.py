# tests/unit/test_analysis.py
import pytest
from app.services.analysis.ast_parser import ASTParser
from app.services.analysis.extractor import EntityExtractor, Entity, Relationship
from app.services.analysis.graph import KnowledgeGraphBuilder, KnowledgeGraph


PYTHON_SAMPLE = '''
import os
from typing import List

class UserService:
    """Manages user operations."""

    def __init__(self, db):
        self.db = db

    def get_user(self, user_id: str) -> dict:
        return self.db.find(user_id)

    def create_user(self, name: str, email: str) -> dict:
        user = {"name": name, "email": email}
        return self.db.insert(user)

def authenticate(service: UserService, token: str) -> bool:
    return service.get_user(token) is not None
'''


def test_ast_parser_parses_python():
    parser = ASTParser()
    tree = parser.parse(PYTHON_SAMPLE, "python")
    assert tree is not None


def test_extractor_finds_classes():
    extractor = EntityExtractor()
    entities = extractor.extract(PYTHON_SAMPLE, "test.py", "python")
    class_names = [e.name for e in entities if e.kind == "class"]
    assert "UserService" in class_names


def test_extractor_finds_functions():
    extractor = EntityExtractor()
    entities = extractor.extract(PYTHON_SAMPLE, "test.py", "python")
    func_names = [e.name for e in entities if e.kind in ("function", "method")]
    assert "authenticate" in func_names
    assert "get_user" in func_names


def test_extractor_finds_imports():
    extractor = EntityExtractor()
    entities = extractor.extract(PYTHON_SAMPLE, "test.py", "python")
    imports = [e.name for e in entities if e.kind == "import"]
    assert "os" in imports or any("os" in n for n in imports)


def test_extractor_captures_line_numbers():
    extractor = EntityExtractor()
    entities = extractor.extract(PYTHON_SAMPLE, "test.py", "python")
    user_service = next(e for e in entities if e.name == "UserService")
    assert user_service.line_start > 0
    assert user_service.line_end >= user_service.line_start


def test_knowledge_graph_builds_from_entities():
    extractor = EntityExtractor()
    entities = extractor.extract(PYTHON_SAMPLE, "test.py", "python")
    builder = KnowledgeGraphBuilder()
    graph = builder.build([("test.py", entities)])
    assert graph.node_count() > 0
    assert "UserService" in graph.get_node_names()


def test_graph_serializes_to_dict():
    extractor = EntityExtractor()
    entities = extractor.extract(PYTHON_SAMPLE, "test.py", "python")
    builder = KnowledgeGraphBuilder()
    graph = builder.build([("test.py", entities)])
    data = graph.to_dict()
    assert "nodes" in data
    assert "edges" in data
    assert isinstance(data["nodes"], list)
