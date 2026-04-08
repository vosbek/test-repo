import pytest
from unittest.mock import MagicMock, patch
from app.services.publisher.github import GitHubWikiPublisher, format_page_for_github


def test_format_page_adds_header():
    content = "Some content here."
    formatted = format_page_for_github("Overview", "1", content)
    assert "# 1. Overview" in formatted
    assert "Some content here" in formatted


def test_format_page_preserves_mermaid():
    content = "```mermaid\ngraph TD\nA-->B\n```"
    formatted = format_page_for_github("Architecture", "2", content)
    assert "```mermaid" in formatted


def test_publisher_builds_sidebar():
    from app.services.generation.planner import WikiSection
    sections = [
        WikiSection("1", "Overview", "desc", [], "none"),
        WikiSection("2", "Architecture", "desc", [], "flowchart"),
        WikiSection("2.1", "Core Components", "desc", [], "none"),
    ]
    publisher = GitHubWikiPublisher("token", "owner", "repo")
    sidebar = publisher.build_sidebar(sections)
    assert "Overview" in sidebar
    assert "Architecture" in sidebar
    assert "Core Components" in sidebar
