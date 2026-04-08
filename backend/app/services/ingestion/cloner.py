import subprocess
import logging
from pathlib import Path
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def parse_repo_url(url: str) -> tuple[str, str, str]:
    """Return (owner, repo_name, clean_https_url)."""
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
        logger.info(f"Repo already cloned at {clone_path}, refreshing")
        try:
            subprocess.run(
                ["git", "-C", str(clone_path), "fetch", "--depth=1", "origin"],
                check=True, capture_output=True, timeout=120
            )
            subprocess.run(
                ["git", "-C", str(clone_path), "reset", "--hard", "FETCH_HEAD"],
                check=True, capture_output=True, timeout=30
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            logger.warning(f"Refresh failed ({e}), using existing clone")
        return str(clone_path)

    clone_path.parent.mkdir(parents=True, exist_ok=True)
    auth_url = clean_url
    if token:
        # Use token in URL but don't log it
        auth_url = clean_url.replace("https://", f"https://oauth2:{token}@")

    logger.info(f"Cloning {owner}/{repo_name}...")
    try:
        subprocess.run(
            ["git", "clone", "--depth=1", "--single-branch", auth_url, str(clone_path)],
            check=True, capture_output=True, timeout=300
        )
    except subprocess.CalledProcessError as e:
        err_msg = e.stderr.decode(errors="ignore") if e.stderr else str(e)
        raise RuntimeError(f"Failed to clone {owner}/{repo_name}: {err_msg}") from e
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Timeout cloning {owner}/{repo_name} (300s exceeded)")

    logger.info(f"Cloned {owner}/{repo_name} to {clone_path}")
    return str(clone_path)
