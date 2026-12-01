import os
import shutil
import tempfile
import re
from pathlib import Path
from typing import Optional, List, Dict, Any


def is_valid_git_url(url: str) -> bool:
    """Validate Git repository URL (https, git, ssh) (FR-1.3)."""
    if not url:
        return False
    url = url.strip()
    pattern = r'^(?:https?|git)://[^\s/$.?#].[^\s]*\.git(?:#[^\s]*)?$|^(?:https?|git)://(?:github\.com|gitlab\.com|bitbucket\.org)/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?$|^git@[A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.git$'
    return bool(re.match(pattern, url)) or url.startswith("http")


IGNORE_GIT_DIFF_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "composer.lock",
    "cargo.lock", "go.sum", "gemfile.lock", "poetry.lock"
}


class GitIngestor:
    """Clones and manages Git repositories for scanning (FR-1.3, FR-1.6)."""

    def __init__(self, temp_base_dir: Optional[Path] = None):
        self.temp_base_dir = temp_base_dir or (Path(tempfile.gettempdir()) / "pdes_clones")
        self.temp_base_dir.mkdir(parents=True, exist_ok=True)

    def clone_repository(self, git_url: str, depth: int = 50) -> Path:
        """Clone remote repository into an isolated directory (FR-1.3)."""
        import git

        repo_name = re.sub(r'[^a-zA-Z0-9_-]', '_', git_url.split('/')[-1].replace('.git', ''))
        unique_dir = self.temp_base_dir / f"{repo_name}_{os.getpid()}_{tempfile.mktemp(prefix='', dir='')}"
        unique_dir.mkdir(parents=True, exist_ok=True)

        try:
            git.Repo.clone_from(git_url, str(unique_dir), depth=depth)
            return unique_dir
        except Exception as e:
            self.cleanup(unique_dir)
            raise RuntimeError(f"Failed to clone Git repository {git_url}: {e}")

    def scan_commit_history(self, repo_dir: Path, max_commits: int = 30) -> List[Dict[str, Any]]:
        """
        Walk git commit history to detect deleted secrets (FR-1.6).
        Correctly parses hunk headers (@@ -line,len +line,len @@) to obtain
        the exact line numbers in the modified/deleted file.
        """
        import git
        history_items: List[Dict[str, Any]] = []

        try:
            repo = git.Repo(str(repo_dir))
            commits = list(repo.iter_commits(max_count=max_commits))

            for i in range(len(commits) - 1):
                c_current = commits[i]      # Child / newer commit
                c_parent = commits[i + 1]   # Parent / older commit
                diffs = c_parent.diff(c_current, create_patch=True)

                for d in diffs:
                    file_rel_path = d.b_path or d.a_path
                    if not file_rel_path:
                        continue

                    # Skip lockfiles and minified files known to contain false-positive checksums
                    filename_lower = Path(file_rel_path).name.lower()
                    if filename_lower in IGNORE_GIT_DIFF_FILES or filename_lower.endswith((".min.js", ".min.css", ".map")):
                        continue

                    if not d.diff:
                        continue

                    patch_str = d.diff.decode('utf-8', errors='ignore') if isinstance(d.diff, bytes) else str(d.diff)
                    
                    # Parse diff patch line by line with accurate line numbers
                    old_line_num = 0
                    new_line_num = 0

                    for raw_line in patch_str.splitlines():
                        if raw_line.startswith("@@"):
                            # Parse hunk header: @@ -old_start,old_count +new_start,new_count @@
                            m = re.search(r'@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@', raw_line)
                            if m:
                                old_line_num = int(m.group(1))
                                new_line_num = int(m.group(2))
                            continue

                        # Skip git metadata lines
                        if raw_line.startswith(("diff --git", "index ", "--- ", "+++ ")):
                            continue

                        if raw_line.startswith("-"):
                            # Deleted / removed line in this commit (FR-1.6)
                            content = raw_line[1:]
                            history_items.append({
                                "commit_hash": c_current.hexsha[:8],
                                "author": str(c_current.author),
                                "commit_message": c_current.message.strip().split("\n")[0],
                                "file_path": file_rel_path,
                                "line_number": old_line_num,
                                "change_type": "deleted",
                                "line_text": content
                            })
                            old_line_num += 1

                        elif raw_line.startswith("+"):
                            # Added line in this commit
                            content = raw_line[1:]
                            history_items.append({
                                "commit_hash": c_current.hexsha[:8],
                                "author": str(c_current.author),
                                "commit_message": c_current.message.strip().split("\n")[0],
                                "file_path": file_rel_path,
                                "line_number": new_line_num,
                                "change_type": "added",
                                "line_text": content
                            })
                            new_line_num += 1

                        else:
                            # Context line unchanged
                            old_line_num += 1
                            new_line_num += 1

        except Exception as e:
            print(f"[GitIngestor] Warning scanning commit history: {e}")

        return history_items

    def cleanup(self, repo_dir: Path):
        """Remove cloned repository directory to free disk space."""
        if repo_dir and repo_dir.exists():
            def on_rm_error(func, path, exc_info):
                try:
                    os.chmod(path, 0o777)
                    func(path)
                except Exception:
                    pass
            shutil.rmtree(str(repo_dir), onerror=on_rm_error)
