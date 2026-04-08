import os
import subprocess
import logging
from pathlib import Path
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def parse_repo_url(url: str) -> tuple[str, str, str]:
    """Return (owner, repo_name, clean_https_url).
    Handles: https://github.com/owner/repo, https://github.com/owner/repo.git,
             github.com/owner/repo (no scheme)
    """
    url = url.strip()
    if not url.startswith("http"):
        url = "https://" + url
    parsed = urlparse(url)
    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) < 2:
        raise ValueError(f"Cannot parse owner/repo from URL: {url}")
    owner = parts[0]
    repo = parts[1].removesuffix(".git")
    clean_url = f"https://github.com/{owner}/{repo}.git"
    return owner, repo, clean_url


def clone_repo(url: str, dest_dir: str, token: str = "") -> str:
    """Clone or update a GitHub repo. Returns absolute path to clone."""
    owner, repo_name, clean_url = parse_repo_url(url)
    clone_path = Path(dest_dir) / owner / repo_name

    if (clone_path / ".git").exists():
        logger.info(f"Repo already cloned at {clone_path}, pulling latest")
        try:
            subprocess.run(
                ["git", "-C", str(clone_path), "pull", "--depth=1", "--ff-only"],
                check=True, capture_output=True, timeout=120
            )
        except subprocess.CalledProcessError:
            logger.warning("Pull failed, using existing clone")
        return str(clone_path)

    clone_path.parent.mkdir(parents=True, exist_ok=True)
    auth_url = clean_url
    if token:
        auth_url = clean_url.replace("https://", f"https://oauth2:{token}@")

    logger.info(f"Cloning {owner}/{repo_name}...")
    subprocess.run(
        ["git", "clone", "--depth=1", "--single-branch", auth_url, str(clone_path)],
        check=True, capture_output=True, timeout=300
    )
    logger.info(f"Cloned to {clone_path}")
    return str(clone_path)
