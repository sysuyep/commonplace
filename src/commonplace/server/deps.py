"""FastAPI 应用状态与配置依赖封装。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import Request

from ..config import AppPaths, get_app_paths, load_app_config, load_providers_config
from ..demo import seed_demo_library
from ..storage import Database, LibraryRepository


@dataclass
class AppRuntime:
    paths: AppPaths
    db: Database
    repo: LibraryRepository
    demo_mode: bool = False
    vault_dir: Path | None = None

    def config(self) -> dict[str, Any]:
        return load_app_config(self.paths)

    def providers(self) -> dict[str, Any]:
        return load_providers_config(self.paths)


def create_runtime(
    *,
    home_override: str | Path | None = None,
    demo: bool = False,
    vault_dir: str | Path | None = None,
) -> AppRuntime:
    paths = get_app_paths(home_override, demo=demo)
    db = Database(paths.db_file)
    repo = LibraryRepository(db)
    if demo:
        seed_demo_library(repo, force_reset=False)
    resolved_vault = Path(vault_dir).expanduser().resolve() if vault_dir else None
    return AppRuntime(paths=paths, db=db, repo=repo, demo_mode=demo, vault_dir=resolved_vault)


def get_runtime(request: Request) -> AppRuntime:
    return request.app.state.runtime
