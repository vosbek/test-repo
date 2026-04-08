import json
import networkx as nx
from dataclasses import dataclass
from app.services.analysis.extractor import Entity


@dataclass
class KnowledgeGraph:
    _graph: nx.DiGraph

    def node_count(self) -> int:
        return self._graph.number_of_nodes()

    def edge_count(self) -> int:
        return self._graph.number_of_edges()

    def get_node_names(self) -> list[str]:
        return [data.get("name", node_id) for node_id, data in self._graph.nodes(data=True)]

    def get_neighbors(self, node: str) -> list[str]:
        return list(self._graph.successors(node))

    def get_file_entities(self, file_path: str) -> list[dict]:
        return [
            {"name": n, **self._graph.nodes[n]}
            for n in self._graph.nodes()
            if self._graph.nodes[n].get("file_path") == file_path
        ]

    def get_subgraph_for_files(self, file_paths: list[str]) -> "KnowledgeGraph":
        nodes = [
            n for n in self._graph.nodes()
            if self._graph.nodes[n].get("file_path") in file_paths
        ]
        sub = self._graph.subgraph(nodes).copy()
        return KnowledgeGraph(sub)

    def to_dict(self) -> dict:
        nodes = []
        for node_id in self._graph.nodes():
            data = dict(self._graph.nodes[node_id])
            nodes.append({"id": node_id, **data})

        edges = []
        for u, v, data in self._graph.edges(data=True):
            edges.append({"source": u, "target": v, **data})

        return {"nodes": nodes, "edges": edges}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


class KnowledgeGraphBuilder:
    def build(self, file_entities: list[tuple[str, list[Entity]]]) -> KnowledgeGraph:
        """
        Build a knowledge graph from (file_path, entities) pairs.
        Nodes = entities. Edges = relationships inferred from imports and nesting.
        """
        g = nx.DiGraph()

        # First pass: add all entity nodes
        for file_path, entities in file_entities:
            for entity in entities:
                if entity.kind == "import":
                    continue  # imports are edges, not nodes
                node_id = f"{file_path}::{entity.name}"
                g.add_node(node_id, **{
                    "name": entity.name,
                    "kind": entity.kind,
                    "file_path": file_path,
                    "line_start": entity.line_start,
                    "line_end": entity.line_end,
                    "docstring": entity.docstring,
                    "signature": entity.signature,
                    "parent": entity.parent,
                })

        # Second pass: add containment edges (method -> class)
        for file_path, entities in file_entities:
            for entity in entities:
                if entity.parent:
                    parent_id = f"{file_path}::{entity.parent}"
                    child_id = f"{file_path}::{entity.name}"
                    if g.has_node(parent_id) and g.has_node(child_id):
                        g.add_edge(parent_id, child_id, kind="contains")

        # Third pass: build module-level import graph
        module_imports: dict[str, list[str]] = {}
        for file_path, entities in file_entities:
            imports = [e for e in entities if e.kind == "import"]
            module_imports[file_path] = [i.name for i in imports]

        # Add file-level nodes for module graph
        for file_path, _ in file_entities:
            if not g.has_node(file_path):
                g.add_node(file_path, kind="module", file_path=file_path, name=file_path)

        return KnowledgeGraph(g)
