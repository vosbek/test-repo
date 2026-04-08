import pytest
from unittest.mock import AsyncMock, patch
from app.services.generation.planner import WikiPlanner, WikiTOC, WikiSection


@pytest.mark.asyncio
async def test_planner_returns_structured_toc():
    mock_llm = AsyncMock()
    mock_llm.complete.return_value = AsyncMock(text='''
{
  "title": "Test Repo",
  "summary": "A test repository",
  "sections": [
    {"number": "1", "title": "Overview", "description": "High-level overview", "source_files": ["README.md"], "diagram_type": "none"},
    {"number": "2", "title": "Architecture", "description": "Core architecture", "source_files": ["src/main.py"], "diagram_type": "flowchart"}
  ]
}
''')
    planner = WikiPlanner(llm=mock_llm)
    graph_summary = {"modules": ["src/main.py"], "key_classes": ["App"]}
    toc = await planner.plan(
        repo_name="test-repo",
        graph_summary=graph_summary,
        file_list=["README.md", "src/main.py"],
    )
    assert isinstance(toc, WikiTOC)
    assert len(toc.sections) == 2
    assert toc.sections[0].number == "1"
    assert toc.sections[0].title == "Overview"
