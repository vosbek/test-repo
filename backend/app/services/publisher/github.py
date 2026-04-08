import subprocess
import tempfile
import logging
from pathlib import Path
from app.services.generation.planner import WikiSection

logger = logging.getLogger(__name__)


def format_page_for_github(title: str, number: str, content: str) -> str:
    """Format a wiki page for GitHub wiki markdown."""
    header = f"# {number}. {title}\n\n"
    return header + content


class GitHubWikiPublisher:
    def __init__(self, token: str, owner: str, repo: str):
        self.token = token
        self.owner = owner
        self.repo = repo
        self.wiki_url = f"https://{token}@github.com/{owner}/{repo}.wiki.git"

    def build_sidebar(self, sections: list[WikiSection]) -> str:
        lines = ["# Wiki Navigation\n"]
        for s in sections:
            indent = "  " * (s.number.count("."))
            lines.append(f"{indent}- [[{s.number}. {s.title}|{s.slug}]]")
        return "\n".join(lines)

    def publish(self, pages: list[dict], sections: list[WikiSection]) -> bool:
        """Push all wiki pages to GitHub wiki."""
        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                subprocess.run(
                    ["git", "clone", self.wiki_url, tmpdir],
                    check=True, capture_output=True
                )
            except subprocess.CalledProcessError:
                # Wiki might not exist yet - init
                subprocess.run(["git", "init", tmpdir], check=True, capture_output=True)

            wiki_path = Path(tmpdir)

            # Write Home page
            home_content = f"# {self.repo} Wiki\n\nWelcome to the generated wiki.\n\n"
            home_content += "\n".join(f"- [[{p['number']}. {p['title']}|{p['slug']}]]" for p in pages)
            (wiki_path / "Home.md").write_text(home_content)

            # Write sidebar
            sidebar = self.build_sidebar(sections)
            (wiki_path / "_Sidebar.md").write_text(sidebar)

            # Write each page
            for page in pages:
                sec = next((s for s in sections if s.slug == page["slug"]), None)
                title = page.get("title", "")
                number = page.get("number", "")
                content = format_page_for_github(title, number, page["content"])
                filename = f"{page['slug']}.md"
                (wiki_path / filename).write_text(content)

            # Commit and push
            subprocess.run(["git", "-C", tmpdir, "add", "-A"], check=True, capture_output=True)
            subprocess.run(
                ["git", "-C", tmpdir, "commit", "-m", f"Update wiki for {self.repo}"],
                check=True, capture_output=True
            )
            subprocess.run(
                ["git", "-C", tmpdir, "push", self.wiki_url, "master"],
                check=True, capture_output=True
            )

        logger.info(f"Published {len(pages)} pages to GitHub wiki")
        return True
