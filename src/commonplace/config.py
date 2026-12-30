"""本地私有目录与配置管理（~/.commonplace/，与开源代码独立存放）。"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import sqlite3
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parent.parent
_ASSETS_DIR = PACKAGE_DIR / "assets"
DEFAULT_PROVIDERS_FILE = _ASSETS_DIR / "default-providers.json"
DEMO_SEED_FILE = _ASSETS_DIR / "seed_bundle.json"


DEFAULT_APP_CONFIG: dict[str, Any] = {
    "schema_version": 2,
    "llm": {
        "provider": "openai_compatible",
        "base_url": "https://api.openai.com/v1",
        "api_key": "",
        "model": "gpt-4o-mini",
        "embedding_model": "",
        "temperature": 0.4,
        "timeout_seconds": 90,
    },
    "weread": {
        "api_key": "",
        "skill_version": "1.0.4",
    },
    "exporters": {
        "obsidian_notes_dir": "",
        "obsidian_vault": "",
        "obsidian_folder": "阅读",
        "notion_token": "",
        "notion_books_db_id": "",
        "notion_topics_db_id": "",
        "flomo_webhook_url": "",
    },
    "preferences": {
        "default_language": "zh-CN",
        "auto_scan_cross_links": True,
        "max_context_chars": 7000,
    },
    "ignored_books": {
        "external_ids": [],
        "titles": [],
        "entries": [],
    },
}


@dataclass(frozen=True)
class AppPaths:
    home: Path
    config_file: Path
    providers_file: Path
    db_file: Path
    book_cache_dir: Path
    uploads_dir: Path
    exports_dir: Path
    demo_mode: bool = False

    def ensure_dirs(self) -> None:
        for directory in (
            self.home,
            self.book_cache_dir,
            self.uploads_dir,
            self.exports_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


_DEMO_MARKER = ".commonplace-demo"


def is_demo_home(home: Path) -> bool:
    marker = home / _DEMO_MARKER
    return not marker.is_symlink() and marker.is_file() and marker.read_bytes() == b"commonplace-demo-v1\n"


_HOME_INIT_FILES = ("library.db", "config.json", "providers.json")


def _has_initialized_home_files(home_dir: Path) -> bool:
    return any((home_dir / name).is_file() for name in _HOME_INIT_FILES)


def _db_has_any_books(db_file: Path) -> bool:
    if not db_file.is_file():
        return False
    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(f"file:{db_file}?mode=ro", uri=True)
        row = conn.execute("SELECT 1 FROM books LIMIT 1").fetchone()
        return row is not None
    except sqlite3.Error:
        return False
    finally:
        if conn is not None:
            conn.close()


def _config_has_user_state(config_file: Path) -> bool:
    if not config_file.is_file():
        return False
    try:
        stored = json.loads(config_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(stored, dict):
        return False
    if stored.get("migrated_from_legacy"):
        return True
    exporters = stored.get("exporters") or {}
    if isinstance(exporters, dict):
        for key in (
            "obsidian_notes_dir",
            "obsidian_vault",
            "notion_token",
            "notion_books_db_id",
            "notion_topics_db_id",
            "flomo_webhook_url",
        ):
            if str(exporters.get(key) or "").strip():
                return True
    llm = stored.get("llm") or {}
    if isinstance(llm, dict) and str(llm.get("api_key") or "").strip():
        return True
    weread = stored.get("weread") or {}
    if isinstance(weread, dict) and str(weread.get("api_key") or "").strip():
        return True
    ignored = normalize_ignored_books(stored.get("ignored_books"))
    return bool(ignored["entries"] or ignored["external_ids"] or ignored["titles"])


def _has_real_user_state(home_dir: Path) -> bool:
    return _db_has_any_books(home_dir / "library.db") or _config_has_user_state(home_dir / "config.json")


def resolve_home_dir(override: str | Path | None = None, *, demo: bool = False) -> Path:
    if override is not None:
        base = Path(override).expanduser().resolve()
    else:
        env_home = (
            os.environ.get("COMMONPLACE_HOME", "").strip()
            or os.environ.get("READING_SYNTHESIS_HOME", "").strip()
        )
        if env_home:
            base = Path(env_home).expanduser().resolve()
        else:
            primary = (Path.home() / ".commonplace").resolve()
            legacy = (Path.home() / ".reading-synthesis").resolve()
            use_legacy = False
            if legacy.exists() and _has_initialized_home_files(legacy):
                if not _has_initialized_home_files(primary):
                    use_legacy = True
                elif not _has_real_user_state(primary) and _has_real_user_state(legacy):
                    use_legacy = True
            base = legacy if use_legacy else primary
    if not demo:
        if is_demo_home(base):
            raise PermissionError("该目录为演示书库，请为个人书库选择独立目录。")
        return base
    # 旧目录即使名为 demo，也可能存放正式书库。未明确标记的旧数据原地保留。
    for home in (base / "demo", base / "demo-isolated"):
        if home.is_symlink() or any(
            path.is_symlink() or (path.exists() and path.stat().st_nlink > 1)
            for path in (home / name for name in _HOME_INIT_FILES)
        ):
            raise PermissionError("演示书库需要独立目录和独立文件，请检查目录设置。")
        if is_demo_home(home) or not _has_initialized_home_files(home):
            return home
    raise PermissionError("演示目录中已有其他书库，请指定独立目录。")


def migrate_legacy_home(
    primary: str | Path | None = None,
    legacy: str | Path | None = None,
) -> dict[str, Any]:
    """将旧版 ~/.reading-synthesis 无损迁移合并至 ~/.commonplace（保留旧目录作为备份，不覆盖目标中已有的新缓存）。"""
    primary_dir = Path(primary).expanduser().resolve() if primary is not None else (Path.home() / ".commonplace").resolve()
    legacy_dir = Path(legacy).expanduser().resolve() if legacy is not None else (Path.home() / ".reading-synthesis").resolve()

    if not legacy_dir.exists() or not _has_initialized_home_files(legacy_dir):
        return {
            "migrated": False,
            "reason": "no_legacy_data",
            "primary": str(primary_dir),
            "legacy": str(legacy_dir),
        }

    if _has_real_user_state(primary_dir):
        return {
            "migrated": False,
            "reason": "primary_already_initialized",
            "primary": str(primary_dir),
            "legacy": str(legacy_dir),
        }

    primary_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("cache/books", "uploads", "exports"):
        (primary_dir / sub).mkdir(parents=True, exist_ok=True)

    migrated_db = False
    book_count = 0
    legacy_db = legacy_dir / "library.db"
    primary_db = primary_dir / "library.db"
    if legacy_db.is_file() and (not primary_db.is_file() or not _db_has_any_books(primary_db)):
        tmp_db = primary_dir / "library.db.migrating"
        if tmp_db.exists():
            tmp_db.unlink()
        src_conn: sqlite3.Connection | None = None
        dst_conn: sqlite3.Connection | None = None
        try:
            src_conn = sqlite3.connect(str(legacy_db))
            dst_conn = sqlite3.connect(str(tmp_db))
            src_conn.backup(dst_conn)
            integrity = dst_conn.execute("PRAGMA integrity_check").fetchone()
            if not integrity or integrity[0] != "ok":
                raise RuntimeError(f"迁移数据库完整性校验失败：{integrity}")
            row = dst_conn.execute("SELECT COUNT(*) FROM books").fetchone()
            book_count = int(row[0]) if row else 0
        except Exception:
            if dst_conn is not None:
                dst_conn.close()
                dst_conn = None
            if tmp_db.exists():
                tmp_db.unlink()
            raise
        finally:
            if src_conn is not None:
                src_conn.close()
            if dst_conn is not None:
                dst_conn.close()

        for sidecar in (
            primary_dir / "library.db-wal",
            primary_dir / "library.db-shm",
        ):
            if sidecar.exists():
                sidecar.unlink()
        tmp_db.replace(primary_db)
        migrated_db = True

    legacy_cfg = legacy_dir / "config.json"
    primary_cfg = primary_dir / "config.json"
    merged_cfg = copy.deepcopy(DEFAULT_APP_CONFIG)
    if legacy_cfg.is_file():
        try:
            stored_legacy = json.loads(legacy_cfg.read_text(encoding="utf-8"))
            if isinstance(stored_legacy, dict):
                merged_cfg = _deep_merge(merged_cfg, stored_legacy)
        except (OSError, ValueError):
            pass
    merged_cfg["migrated_from_legacy"] = True
    merged_cfg["migrated_at"] = datetime.now(timezone.utc).isoformat()
    _safe_write_json(primary_cfg, merged_cfg, private=True)

    legacy_providers = legacy_dir / "providers.json"
    primary_providers = primary_dir / "providers.json"
    if legacy_providers.is_file() and not primary_providers.is_file():
        shutil.copy2(legacy_providers, primary_providers)
        try:
            os.chmod(primary_providers, 0o600)
        except OSError:
            pass

    copied_files = 0
    preserved_existing_files = 0
    for sub_name in ("cache", "exports", "uploads"):
        src_root = legacy_dir / sub_name
        if not src_root.is_dir():
            continue
        dst_root = primary_dir / sub_name
        for src_path in src_root.rglob("*"):
            if not src_path.is_file():
                continue
            rel = src_path.relative_to(src_root)
            dst_path = dst_root / rel
            if dst_path.exists():
                preserved_existing_files += 1
                continue
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dst_path)
            copied_files += 1

    return {
        "migrated": True,
        "primary": str(primary_dir),
        "legacy": str(legacy_dir),
        "migrated_db": migrated_db,
        "book_count": book_count,
        "copied_files": copied_files,
        "preserved_existing_files": preserved_existing_files,
    }


def get_app_paths(override: str | Path | None = None, *, demo: bool = False) -> AppPaths:
    home = resolve_home_dir(override, demo=demo)
    paths = paths_for_home(home, demo=demo)
    paths.ensure_dirs()
    if demo and not is_demo_home(home):
        with (home / _DEMO_MARKER).open("xb") as marker:
            marker.write(b"commonplace-demo-v1\n")
    return paths


def paths_for_home(home: Path, *, demo: bool = False) -> AppPaths:
    """从已打开的书库定位同目录配置，不切换书库或创建目录。"""
    return AppPaths(
        home=home,
        config_file=home / "config.json",
        providers_file=home / "providers.json",
        db_file=home / "library.db",
        book_cache_dir=home / "cache" / "books",
        uploads_dir=home / "uploads",
        exports_dir=home / "exports",
        demo_mode=demo,
    )


def _deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def _safe_write_json(path: Path, data: dict[str, Any], *, private: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if private:
        try:
            os.chmod(tmp_path, 0o600)
        except OSError:
            pass
    tmp_path.replace(path)
    if private:
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass


_ENV_CONFIG_OVERRIDES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("llm", "api_key", ("COMMONPLACE_LLM_API_KEY", "READING_SYNTHESIS_LLM_API_KEY", "OPENAI_API_KEY")),
    ("llm", "base_url", ("COMMONPLACE_LLM_BASE_URL", "READING_SYNTHESIS_LLM_BASE_URL", "OPENAI_BASE_URL")),
    ("llm", "model", ("COMMONPLACE_LLM_MODEL", "READING_SYNTHESIS_LLM_MODEL", "OPENAI_MODEL")),
    ("weread", "api_key", ("COMMONPLACE_WEREAD_API_KEY", "WEREAD_API_KEY")),
    ("exporters", "notion_token", ("COMMONPLACE_NOTION_TOKEN", "COMMONPLACE_NOTION_API_KEY", "NOTION_API_KEY")),
    ("exporters", "notion_books_db_id", ("COMMONPLACE_NOTION_BOOKS_DB_ID", "NOTION_BOOKS_DB_ID")),
    ("exporters", "flomo_webhook_url", ("COMMONPLACE_FLOMO_WEBHOOK_URL", "FLOMO_WEBHOOK_URL")),
)


def get_active_env_overrides() -> dict[tuple[str, str], tuple[str, str]]:
    """收集当前进程中已显式设置的非空配置环境变量（按优先级取首个有效值）。"""
    active: dict[tuple[str, str], tuple[str, str]] = {}
    for section, key, env_names in _ENV_CONFIG_OVERRIDES:
        for env_name in env_names:
            raw = os.environ.get(env_name)
            if raw is not None and raw.strip():
                active[(section, key)] = (env_name, raw.strip())
                break
    return active


def load_stored_app_config(paths: AppPaths) -> dict[str, Any]:
    """仅读取本地持久化 config.json（叠加默认值），不应用临时环境变量覆盖。"""
    config = copy.deepcopy(DEFAULT_APP_CONFIG)
    if paths.config_file.is_file():
        try:
            stored = json.loads(paths.config_file.read_text(encoding="utf-8"))
            if isinstance(stored, dict):
                config = _deep_merge(config, stored)
        except (OSError, ValueError):
            pass
    return config


def load_app_config(paths: AppPaths) -> dict[str, Any]:
    config = load_stored_app_config(paths)
    # 临时环境变量优先级始终高于本地持久化配置，仅在运行时生效，绝不写回 config.json
    for (section, key), (_, value) in get_active_env_overrides().items():
        config.setdefault(section, {})[key] = value
    return config


def save_app_config(paths: AppPaths, patch: dict[str, Any]) -> dict[str, Any]:
    current = load_stored_app_config(paths)
    updated = _deep_merge(current, patch)
    _safe_write_json(paths.config_file, updated, private=True)
    return updated


def mask_secret(value: str) -> str:
    clean = (value or "").strip()
    if not clean:
        return ""
    if len(clean) <= 8:
        return "*" * len(clean)
    return f"{clean[:4]}{'*' * (len(clean) - 8)}{clean[-4:]}"


def sanitize_config_for_ui(config: dict[str, Any]) -> dict[str, Any]:
    safe = copy.deepcopy(config)
    for section, key in (
        ("llm", "api_key"),
        ("weread", "api_key"),
        ("exporters", "notion_token"),
        ("exporters", "flomo_webhook_url"),
    ):
        raw = str(safe.get(section, {}).get(key, "") or "")
        safe.setdefault(section, {})[f"{key}_configured"] = bool(raw.strip())
        safe[section][key] = mask_secret(raw) if raw else ""
    return safe


def load_default_providers_doc() -> dict[str, Any]:
    if DEFAULT_PROVIDERS_FILE.is_file():
        try:
            data = json.loads(DEFAULT_PROVIDERS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    return {"schema_version": 2, "providers": [], "opds_catalogs": [], "local_library_dirs": []}


def load_providers_config(paths: AppPaths) -> dict[str, Any]:
    if paths.providers_file.is_file():
        try:
            data = json.loads(paths.providers_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("schema_version", 2)
                data.setdefault("providers", [])
                data.setdefault("opds_catalogs", [])
                data.setdefault("local_library_dirs", [])
                return data
        except (OSError, ValueError):
            pass
    default_doc = load_default_providers_doc()
    _safe_write_json(paths.providers_file, default_doc, private=True)
    return default_doc


def save_providers_config(paths: AppPaths, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = {
        "schema_version": 2,
        "providers": list(payload.get("providers", [])),
        "opds_catalogs": list(payload.get("opds_catalogs", [])),
        "local_library_dirs": list(payload.get("local_library_dirs", [])),
    }
    _safe_write_json(paths.providers_file, normalized, private=True)
    return normalized


def normalize_ignored_title(raw: str) -> str:
    """将书名规范化为用于忽略匹配的主书名（去除书名号、样稿后缀与副标题）。"""
    text = unicodedata.normalize("NFKC", str(raw or "")).strip()
    text = re.sub(r"[《》〈〉「」『』]", "", text).strip()
    text = re.sub(r"-(深度阅读样稿|划线思想图谱|读厚读薄).*$", "", text).strip()
    parts = re.split(r"[：:（(]", text, maxsplit=1)
    primary = parts[0].strip() if len(parts[0].strip()) >= 2 else text
    return re.sub(r"\s+", " ", primary).strip()


def normalize_ignored_books(raw: Any) -> dict[str, Any]:
    """规整 ignored_books 结构，保证 external_ids / titles / entries 始终完整且无重复。"""
    src = raw if isinstance(raw, dict) else {}
    ext_ids: list[str] = []
    seen_ext: set[str] = set()
    for item in src.get("external_ids") or []:
        val = str(item or "").strip()
        if val and val not in seen_ext:
            seen_ext.add(val)
            ext_ids.append(val)

    titles: list[str] = []
    seen_titles: set[str] = set()
    for item in src.get("titles") or []:
        norm = normalize_ignored_title(str(item or ""))
        key = norm.casefold()
        if norm and key not in seen_titles:
            seen_titles.add(key)
            titles.append(norm)

    entries: list[dict[str, Any]] = []
    covered_ext: set[str] = set()
    covered_titles: set[str] = set()
    for item in src.get("entries") or []:
        if not isinstance(item, dict):
            continue
        eid = str(item.get("external_id") or "").strip()
        title = normalize_ignored_title(str(item.get("title") or ""))
        bid = str(item.get("book_id") or "").strip()
        if not (eid or title or bid):
            continue
        if eid and eid not in seen_ext:
            seen_ext.add(eid)
            ext_ids.append(eid)
        if title and title.casefold() not in seen_titles:
            seen_titles.add(title.casefold())
            titles.append(title)
        if eid:
            covered_ext.add(eid)
        if title:
            covered_titles.add(title.casefold())
        entries.append(
            {
                "book_id": bid,
                "external_id": eid,
                "title": title,
                "author": str(item.get("author") or "").strip(),
                "source_mode": str(item.get("source_mode") or "").strip(),
                "ignored_at": str(item.get("ignored_at") or "").strip(),
            }
        )

    for title in titles:
        if title.casefold() not in covered_titles:
            entries.append(
                {
                    "book_id": "",
                    "external_id": "",
                    "title": title,
                    "author": "",
                    "source_mode": "",
                    "ignored_at": "",
                }
            )
            covered_titles.add(title.casefold())

    for eid in ext_ids:
        if eid not in covered_ext:
            entries.append(
                {
                    "book_id": "",
                    "external_id": eid,
                    "title": "",
                    "author": "",
                    "source_mode": "",
                    "ignored_at": "",
                }
            )
            covered_ext.add(eid)

    return {
        "external_ids": ext_ids,
        "titles": titles,
        "entries": entries,
    }


def is_book_ignored(
    ignored_books: dict[str, Any] | None,
    *,
    external_id: str = "",
    title: str = "",
    title_clean: str = "",
    book_id: str = "",
) -> bool:
    """按 external_book_id 或规范化主书名判断书籍是否处于忽略列表中。"""
    if not ignored_books:
        return False
    norm = normalize_ignored_books(ignored_books)
    eid = str(external_id or "").strip()
    if book_id and any(entry["book_id"] == book_id for entry in norm["entries"]):
        return True
    if eid and eid in norm["external_ids"]:
        return True
    ignored_title_keys = {t.casefold() for t in norm["titles"]}
    for cand in (title_clean, title):
        ct = normalize_ignored_title(cand)
        if ct and ct.casefold() in ignored_title_keys:
            return True
    return False


def get_ignored_books(paths: AppPaths) -> dict[str, Any]:
    cfg = load_app_config(paths)
    return normalize_ignored_books(cfg.get("ignored_books"))


def add_ignored_book(
    paths: AppPaths,
    *,
    external_id: str = "",
    title: str = "",
    book_id: str = "",
    author: str = "",
    source_mode: str = "",
) -> dict[str, Any]:
    """将指定书目加入 ignored_books 并持久化到 config.json。"""
    current = get_ignored_books(paths)
    eid = str(external_id or "").strip()
    clean_title = normalize_ignored_title(title)
    bid = str(book_id or "").strip()
    clean_author = str(author or "").strip()
    clean_mode = str(source_mode or "").strip()
    if not (eid or clean_title or bid):
        return current

    ext_ids = list(current["external_ids"])
    if eid and eid not in ext_ids:
        ext_ids.append(eid)

    titles = list(current["titles"])
    title_keys = {t.casefold() for t in titles}
    if clean_title and clean_title.casefold() not in title_keys:
        titles.append(clean_title)

    now_iso = datetime.now(timezone.utc).isoformat()
    entries = list(current["entries"])
    matched_idx = -1
    for idx, entry in enumerate(entries):
        if (
            (eid and entry.get("external_id") == eid)
            or (clean_title and entry.get("title", "").casefold() == clean_title.casefold())
            or (bid and entry.get("book_id") == bid)
        ):
            matched_idx = idx
            break
    new_entry = {
        "book_id": bid or (entries[matched_idx]["book_id"] if matched_idx >= 0 else ""),
        "external_id": eid or (entries[matched_idx]["external_id"] if matched_idx >= 0 else ""),
        "title": clean_title or (entries[matched_idx]["title"] if matched_idx >= 0 else ""),
        "author": clean_author or (entries[matched_idx]["author"] if matched_idx >= 0 else ""),
        "source_mode": clean_mode or (entries[matched_idx]["source_mode"] if matched_idx >= 0 else ""),
        "ignored_at": now_iso,
    }
    if matched_idx >= 0:
        entries[matched_idx] = new_entry
    else:
        entries.append(new_entry)

    updated = normalize_ignored_books({"external_ids": ext_ids, "titles": titles, "entries": entries})
    save_app_config(paths, {"ignored_books": updated})
    return updated


def remove_ignored_book(
    paths: AppPaths,
    *,
    external_id: str = "",
    title: str = "",
    book_id: str = "",
) -> dict[str, Any]:
    """从 ignored_books 移除指定书目（同步清除交叉关联的 external_id 与 title），并持久化。"""
    current = get_ignored_books(paths)
    target_eid = str(external_id or "").strip()
    target_title_key = normalize_ignored_title(title).casefold()
    target_bid = str(book_id or "").strip()
    if not (target_eid or target_title_key or target_bid):
        return current

    drop_eids: set[str] = {target_eid} if target_eid else set()
    drop_title_keys: set[str] = {target_title_key} if target_title_key else set()
    remaining_entries: list[dict[str, Any]] = []

    for entry in current["entries"]:
        e_eid = str(entry.get("external_id") or "").strip()
        e_title_key = normalize_ignored_title(str(entry.get("title") or "")).casefold()
        e_bid = str(entry.get("book_id") or "").strip()
        matches = (
            (target_eid and e_eid == target_eid)
            or (target_title_key and e_title_key == target_title_key)
            or (target_bid and e_bid == target_bid)
        )
        if matches:
            if e_eid:
                drop_eids.add(e_eid)
            if e_title_key:
                drop_title_keys.add(e_title_key)
        else:
            remaining_entries.append(entry)

    remaining_ext = [x for x in current["external_ids"] if x not in drop_eids]
    remaining_titles = [t for t in current["titles"] if t.casefold() not in drop_title_keys]
    updated = normalize_ignored_books(
        {"external_ids": remaining_ext, "titles": remaining_titles, "entries": remaining_entries}
    )
    save_app_config(paths, {"ignored_books": updated})
    return updated


def clear_ignored_books(paths: AppPaths) -> dict[str, Any]:
    """清空全部忽略书目记录。"""
    empty = {"external_ids": [], "titles": [], "entries": []}
    save_app_config(paths, {"ignored_books": empty})
    return empty


def restore_books(
    paths: AppPaths, *, book_id: str = "", external_id: str = "", title: str = "", restore_all: bool = False,
) -> dict[str, Any]:
    """各入口共用的恢复操作，只修改隐藏清单。"""
    if restore_all is not True and not (book_id.strip() or external_id.strip() or title.strip()):
        raise ValueError("请选择要恢复的书目，或选择恢复全部书目。")
    before = get_ignored_books(paths)
    after = clear_ignored_books(paths) if restore_all is True else remove_ignored_book(
        paths, book_id=book_id, external_id=external_id, title=title,
    )
    count = len(before["entries"]) - len(after["entries"])
    return {"ok": True, "restored_count": count, "ignored_books": after,
            "message": f"已解除 {count} 本书的隐藏设置。" if count else "未找到匹配的隐藏书目。"}


# ---------- 统一最终笔记目录解析（供导出器、书斋看板、CLI、MCP 及插件共用） ----------

_TOPIC_SUBDIR_NAMES = ("主题阅读", "主题对读", "对比视角", "跨书专题", "核心专题", "专题")


@dataclass(frozen=True)
class NotesDirResolution:
    """最终笔记目录的统一解析结果。"""

    notes_dir: Path | None
    vault_root: Path | None
    relative_folder: str
    source: str
    is_configured: bool
    warnings: list[str]
    legacy_dirs: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "notes_dir": str(self.notes_dir) if self.notes_dir is not None else "",
            "vault_root": str(self.vault_root) if self.vault_root is not None else "",
            "relative_folder": self.relative_folder,
            "source": self.source,
            "is_configured": self.is_configured,
            "warnings": list(self.warnings),
            "legacy_dirs": list(self.legacy_dirs),
        }


def _clean_folder_name(raw: Any) -> str:
    text = str(raw or "").strip().strip("/\\")
    if text in {"", "."}:
        return ""
    return text


def _has_obsidian_marker(directory: Path) -> bool:
    try:
        return (directory / ".obsidian").is_dir()
    except OSError:
        return False


def _collect_note_files(directory: Path) -> list[str]:
    if not directory.is_dir():
        return []
    found: list[str] = []
    for fp in sorted(directory.glob("*.md")):
        if not fp.name.startswith("."):
            found.append(fp.name)
    for fp in sorted(directory.glob("*.canvas")):
        if not fp.name.startswith("."):
            found.append(fp.name)
    for sub in _TOPIC_SUBDIR_NAMES:
        sub_dir = directory / sub
        if sub_dir.is_dir():
            for fp in sorted(sub_dir.glob("*.md")):
                if not fp.name.startswith("."):
                    found.append(f"{sub}/{fp.name}")
    return found


def _dir_has_notes(directory: Path) -> bool:
    return bool(_collect_note_files(directory))


def inspect_notes_dir_differences(
    notes_dir: Path | None,
    *,
    legacy_folder_name: str = "阅读",
    previous_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """检测旧嵌套目录或原笔记目录中残留的笔记文件，仅返回差异清单，绝不自动移动文件。"""
    if notes_dir is None:
        return []
    target = notes_dir.expanduser().resolve()
    diffs: list[dict[str, Any]] = []
    seen_paths: set[Path] = {target}

    folder = _clean_folder_name(legacy_folder_name) or "阅读"
    nested = (target / folder).resolve()
    if nested not in seen_paths and nested.is_dir():
        files = _collect_note_files(nested)
        if files:
            seen_paths.add(nested)
            diffs.append(
                {
                    "kind": "legacy_nested_dir",
                    "path": str(nested),
                    "note_files": files,
                    "note_count": len(files),
                    "message": (
                        f"检测到旧嵌套目录 {nested} 中仍有 {len(files)} 个笔记文件，"
                        "系统未自动移动这些文件，请按需手动核对整理。"
                    ),
                }
            )

    if previous_dir is not None:
        prev = previous_dir.expanduser().resolve()
        if prev not in seen_paths and prev.is_dir():
            files = _collect_note_files(prev)
            if files:
                seen_paths.add(prev)
                diffs.append(
                    {
                        "kind": "previous_notes_dir",
                        "path": str(prev),
                        "note_files": files,
                        "note_count": len(files),
                        "message": (
                            f"原笔记目录 {prev} 中保留有 {len(files)} 个笔记文件，"
                            "更改目录不会自动移动已有文件。"
                        ),
                    }
                )
    return diffs


def _disambiguate_vault_dir(
    base_dir: Path,
    folder: str,
    *,
    treat_as_override: bool = False,
) -> tuple[Path, Path, str, str]:
    if not folder:
        if _has_obsidian_marker(base_dir.parent):
            return base_dir, base_dir.parent, base_dir.name, ("override" if treat_as_override else "direct_vault_dir")
        return base_dir, base_dir, "", ("override" if treat_as_override else "direct_vault_dir")

    # 路径末尾已与子目录同名（如 .../书库/阅读 + folder="阅读"），严禁拼接双层嵌套
    if base_dir.name == folder:
        return base_dir, base_dir.parent, folder, "direct_vault_dir"

    # 明确的 Obsidian Vault 根目录（含 .obsidian 文件夹），按旧版根目录 + 子目录解析
    if _has_obsidian_marker(base_dir):
        return base_dir / folder, base_dir, folder, "legacy_vault_subfolder"

    # 目标目录本身已直接存放笔记文件，按最终笔记目录直接读写
    if _dir_has_notes(base_dir):
        if _has_obsidian_marker(base_dir.parent):
            return base_dir, base_dir.parent, base_dir.name, "direct_vault_dir"
        return base_dir, base_dir, "", "direct_vault_dir"

    # 兼容旧版未含 .obsidian 的根目录 + 子目录写法（如 tests 中 target_root=tmp_path/vault, folder="阅读"）
    return base_dir / folder, base_dir, folder, "legacy_vault_subfolder"


def resolve_notes_dir(
    config: dict[str, Any] | None = None,
    *,
    vault_override: str | Path | None = None,
    folder_override: str | None = None,
    fallback_dir: Path | None = None,
    previous_dir: Path | None = None,
) -> NotesDirResolution:
    """
    统一解析最终笔记目录：
    1. 若显式传入 vault_override，优先解析该路径（结合 folder_override 与消歧规则，绝不产生双层同名嵌套）；
    2. 若配置存在 obsidian_notes_dir（书斋选定的最终笔记目录），直接使用该目录，绝不再拼接 obsidian_folder；
    3. 兼容旧配置中的 obsidian_vault + obsidian_folder（自动识别末尾同名目录、含笔记目录与含 .obsidian 的 Vault 根目录）；
    4. 未配置时可选回退至 fallback_dir；
    5. 同步检测旧嵌套目录或原目录中的残留文件并输出差异清单（不自动移动任何文件）。
    """
    if isinstance(config, dict) and isinstance(config.get("exporters"), dict):
        exp_cfg: dict[str, Any] = config["exporters"]
    elif isinstance(config, dict):
        exp_cfg = config
    else:
        exp_cfg = {}

    cfg_notes_dir = str(exp_cfg.get("obsidian_notes_dir") or "").strip()
    cfg_vault = str(exp_cfg.get("obsidian_vault") or "").strip()
    has_cfg_folder = "obsidian_folder" in exp_cfg
    cfg_folder = _clean_folder_name(exp_cfg.get("obsidian_folder")) if has_cfg_folder else "阅读"
    legacy_folder_hint = _clean_folder_name(folder_override) or cfg_folder or "阅读"

    notes_dir: Path | None = None
    vault_root: Path | None = None
    relative_folder = ""
    source = "unconfigured"
    is_configured = False

    override_raw = str(vault_override).strip() if vault_override is not None else ""
    if override_raw:
        base = Path(override_raw).expanduser().resolve()
        eff_folder = _clean_folder_name(folder_override) if folder_override is not None else cfg_folder
        notes_dir, vault_root, relative_folder, source = _disambiguate_vault_dir(
            base,
            eff_folder,
            treat_as_override=True,
        )
        is_configured = True
    elif cfg_notes_dir:
        notes_dir = Path(cfg_notes_dir).expanduser().resolve()
        if _has_obsidian_marker(notes_dir.parent):
            vault_root = notes_dir.parent
            relative_folder = notes_dir.name
        else:
            vault_root = notes_dir
            relative_folder = ""
        source = "explicit_notes_dir"
        is_configured = True
    elif cfg_vault:
        base = Path(cfg_vault).expanduser().resolve()
        eff_folder = _clean_folder_name(folder_override) if folder_override is not None else cfg_folder
        notes_dir, vault_root, relative_folder, source = _disambiguate_vault_dir(
            base,
            eff_folder,
            treat_as_override=False,
        )
        is_configured = True
    elif fallback_dir is not None:
        fb = Path(fallback_dir).expanduser().resolve()
        eff_folder = _clean_folder_name(folder_override) if folder_override is not None else (cfg_folder or "阅读")
        if not eff_folder or fb.name == eff_folder:
            notes_dir = fb
            vault_root = fb
            relative_folder = ""
        else:
            notes_dir = fb / eff_folder
            vault_root = fb
            relative_folder = eff_folder
        source = "fallback"
        is_configured = False

    legacy_dirs = inspect_notes_dir_differences(
        notes_dir,
        legacy_folder_name=legacy_folder_hint,
        previous_dir=previous_dir,
    )
    warnings = [item["message"] for item in legacy_dirs]
    return NotesDirResolution(
        notes_dir=notes_dir,
        vault_root=vault_root,
        relative_folder=relative_folder,
        source=source,
        is_configured=is_configured,
        warnings=warnings,
        legacy_dirs=legacy_dirs,
    )
