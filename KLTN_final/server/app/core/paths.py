import os
from pathlib import Path


def get_repo_root() -> Path:
    """
    Find the root directory containing 'database' and 'Data'.
    Supports local dev (Windows/Mac/Linux), Docker volume mounts, and custom env var REPO_ROOT.
    """
    # 1. Explicit environment variable
    env_root = os.environ.get("REPO_ROOT")
    if env_root:
        p = Path(env_root)
        if p.exists():
            return p

    # 2. Check ancestors of current file
    for p in Path(__file__).resolve().parents:
        if (p / "database" / "runtime_store.json").exists() or (p / "Data").exists():
            return p

    # 3. Check Docker mounted /workspace
    if Path("/workspace/database").exists() or Path("/workspace/Data").exists():
        return Path("/workspace")

    # 4. Check root /database or /Data
    if Path("/database").exists() or Path("/Data").exists():
        return Path("/")

    # 5. Check current working directory
    cwd = Path.cwd()
    if (cwd / "database").exists() or (cwd / "Data").exists():
        return cwd
    if (cwd.parent / "database").exists() or (cwd.parent / "Data").exists():
        return cwd.parent

    # Default fallback
    try:
        return Path(__file__).resolve().parents[3]
    except Exception:
        return Path("/")
