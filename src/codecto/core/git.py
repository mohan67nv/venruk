"""
Git integration — diff-aware scanning, history analysis.

Provides incremental scanning by detecting which files changed
since the last commit, enabling the `--changed` and `review-pr` modes.
"""

from __future__ import annotations

from pathlib import Path

from codecto.core.exceptions import GitError
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


def is_git_repo(root_path: Path) -> bool:
    """Check if the path is inside a Git repository."""
    try:
        import git
        git.Repo(root_path, search_parent_directories=True)
        return True
    except Exception:
        return False


def get_changed_files(
    root_path: Path,
    against: str = "HEAD",
    staged_only: bool = False,
) -> list[str]:
    """
    Get list of files changed relative to a git ref.

    Args:
        root_path: Project root directory.
        against: Git ref to diff against (default: HEAD).
        staged_only: If True, only return staged (added) files.

    Returns:
        List of relative file paths that have changed.

    Raises:
        GitError: If git operations fail.
    """
    try:
        import git

        repo = git.Repo(root_path, search_parent_directories=True)

        if staged_only:
            # Staged changes (git diff --cached)
            diffs = repo.index.diff("HEAD")
        else:
            # Working directory changes (unstaged + staged)
            diffs = repo.head.commit.diff(None)

        changed = []
        for diff in diffs:
            if diff.a_path:
                changed.append(diff.a_path)
            if diff.b_path and diff.b_path != diff.a_path:
                changed.append(diff.b_path)

        # Also include untracked files
        if not staged_only:
            changed.extend(repo.untracked_files)

        # Deduplicate and sort
        changed = sorted(set(changed))

        logger.info(
            "git_changed_files",
            count=len(changed),
            against=against,
            staged_only=staged_only,
        )

        return changed

    except ImportError:
        raise GitError(
            "GitPython is not installed.",
            hint="Install with: uv pip install gitpython",
        )
    except Exception as e:
        raise GitError(
            f"Failed to get changed files: {e}",
            hint="Ensure you're inside a git repository.",
        ) from e


def get_current_branch(root_path: Path) -> str | None:
    """Get the current branch name."""
    try:
        import git
        repo = git.Repo(root_path, search_parent_directories=True)
        return str(repo.active_branch)
    except Exception:
        return None


def get_current_commit(root_path: Path) -> str | None:
    """Get the current commit SHA (short)."""
    try:
        import git
        repo = git.Repo(root_path, search_parent_directories=True)
        return repo.head.commit.hexsha[:8]
    except Exception:
        return None


def get_repo_name(root_path: Path) -> str | None:
    """Infer the repository name from the remote URL or directory name."""
    try:
        import git
        repo = git.Repo(root_path, search_parent_directories=True)
        if repo.remotes:
            url = repo.remotes[0].url
            # Extract name from URL like git@github.com:org/repo.git
            name = url.rstrip("/").rstrip(".git").split("/")[-1]
            return name
    except Exception:
        pass
    return root_path.name
