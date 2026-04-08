import json
import re
import logging
from dataclasses import dataclass, field
from app.llm.base import LLMClient
from app.prompts.wiki import ARCHITECTURE_SYNTHESIS_PROMPT, TOC_PLANNING_PROMPT

logger = logging.getLogger(__name__)


@dataclass
class WikiSection:
    number: str
    title: str
    description: str
    source_files: list[str]
    diagram_type: str
    slug: str = ""

    def __post_init__(self):
        if not self.slug:
            self.slug = re.sub(r'[^a-z0-9]+', '-', self.title.lower()).strip('-')


@dataclass
class WikiTOC:
    title: str
    summary: str
    sections: list[WikiSection]


class WikiPlanner:
    def __init__(self, llm: LLMClient):
        self._llm = llm

    async def synthesize_architecture(
        self,
        repo_name: str,
        file_list: list[str],
        entity_summary: str,
        module_graph: str,
    ) -> dict:
        file_sample = "\n".join(file_list[:80])
        prompt = ARCHITECTURE_SYNTHESIS_PROMPT.format(
            repo_name=repo_name,
            file_count=len(file_list),
            file_sample=file_sample,
            entity_summary=entity_summary,
            module_graph=module_graph,
        )
        resp = await self._llm.complete(prompt, max_tokens=2000, temperature=0.1)
        return self._parse_json(resp.text)

    async def plan(
        self,
        repo_name: str,
        graph_summary: dict,
        file_list: list[str],
    ) -> WikiTOC:
        file_list_str = "\n".join(file_list[:150])
        components_str = json.dumps(graph_summary.get("key_components", []), indent=2)
        arch_str = graph_summary.get("summary", "")

        prompt = TOC_PLANNING_PROMPT.format(
            repo_name=repo_name,
            architecture_summary=arch_str,
            components=components_str,
            file_list=file_list_str,
        )
        resp = await self._llm.complete(prompt, max_tokens=3000, temperature=0.1)
        data = self._parse_json(resp.text)

        sections = [
            WikiSection(
                number=s["number"],
                title=s["title"],
                description=s["description"],
                source_files=s.get("source_files", []),
                diagram_type=s.get("diagram_type", "none"),
            )
            for s in data.get("sections", [])
        ]

        return WikiTOC(
            title=data.get("title", f"{repo_name} Wiki"),
            summary=data.get("summary", ""),
            sections=sections,
        )

    def _parse_json(self, text: str) -> dict:
        # Strip markdown code fences
        text = re.sub(r'^```(?:json)?\s*\n?', '', text.strip())
        text = re.sub(r'\n?```$', '', text)
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse failed: {e}\nText: {text[:500]}")
            return {}
