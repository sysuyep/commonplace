"""系统健康检查、私有配置、自定义直链与 OPDS 书源管理及演示重置接口。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .. import __version__
from ..config import (
    clear_ignored_books,
    get_active_env_overrides,
    mask_secret,
    resolve_notes_dir,
    sanitize_config_for_ui,
    save_app_config,
    save_providers_config,
)
from ..demo import seed_demo_library
from ..ingestors import find_macos_apple_books_dbs
from ..llm import LLMClient
from ..sources import validate_providers_config
from .deps import AppRuntime, get_runtime

router = APIRouter(prefix="/api/v1", tags=["settings"])


class SettingsUpdateRequest(BaseModel):
    llm: dict[str, Any] | None = None
    weread: dict[str, Any] | None = None
    exporters: dict[str, Any] | None = None
    preferences: dict[str, Any] | None = None


class ProvidersUpdateRequest(BaseModel):
    providers: list[dict[str, Any]]
    opds_catalogs: list[dict[str, Any]] = []
    local_library_dirs: list[str] = []


def _strip_masked_secrets(patch: dict[str, Any]) -> dict[str, Any]:
    """若前端回传的是脱敏星号字符串或当前环境变量覆盖值，则不覆盖本机持久配置。"""
    active_env = get_active_env_overrides()
    cleaned: dict[str, Any] = {}
    for section, value in patch.items():
        if not isinstance(value, dict):
            cleaned[section] = value
            continue
        sec_copy = {}
        for k, v in value.items():
            if k.endswith("_configured"):
                continue
            if isinstance(v, str) and "****" in v and k in {"api_key", "notion_token", "flomo_webhook_url"}:
                continue
            env_hit = active_env.get((section, k))
            if env_hit is not None and isinstance(v, str):
                _, env_val = env_hit
                if v.strip() in {env_val, mask_secret(env_val)}:
                    continue
            sec_copy[k] = v
        cleaned[section] = sec_copy
    return cleaned


@router.get("/health")
def api_health(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    cfg = rt.config()
    llm_ready = LLMClient(cfg.get("llm")).is_configured
    bk_db, ae_db = find_macos_apple_books_dbs()
    return {
        "ok": True,
        "version": __version__,
        "demo_mode": rt.demo_mode,
        "home_dir": str(rt.paths.home),
        "book_count": len(rt.repo.list_books()),
        "topic_count": len(rt.repo.list_topic_cards()),
        "roundtable_count": len(rt.repo.list_roundtables()),
        "checkup_count": len(rt.repo.list_annual_checkups()),
        "llm_configured": llm_ready,
        "apple_books_available": bool(bk_db and ae_db),
    }


@router.get("/settings")
def api_get_settings(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    cfg = rt.config()
    notes_res = resolve_notes_dir(cfg)
    active_env = get_active_env_overrides()
    return {
        "settings": sanitize_config_for_ui(cfg),
        "notes_dir_info": notes_res.to_dict(),
        "env_overrides": [f"{sec}.{key}" for sec, key in active_env],
        "home_dir": str(rt.paths.home),
        "demo_mode": rt.demo_mode,
    }


@router.put("/settings")
def api_update_settings(req: SettingsUpdateRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    prev_res = resolve_notes_dir(rt.config())
    raw_patch = {k: v for k, v in req.model_dump(exclude_none=True).items()}
    cleaned = _strip_masked_secrets(raw_patch)
    exp_patch = cleaned.get("exporters")
    if isinstance(exp_patch, dict):
        # 若显式修改了 obsidian_vault 而未同时提供 obsidian_notes_dir，清空旧 obsidian_notes_dir 避免遮蔽
        if "obsidian_vault" in exp_patch and "obsidian_notes_dir" not in exp_patch:
            exp_patch["obsidian_notes_dir"] = ""
        elif "obsidian_notes_dir" in exp_patch:
            val = str(exp_patch.get("obsidian_notes_dir") or "").strip()
            exp_patch["obsidian_notes_dir"] = val
            exp_patch.setdefault("obsidian_vault", val)
            if val:
                exp_patch.setdefault("obsidian_folder", "")
    save_app_config(rt.paths, cleaned)
    effective_cfg = rt.config()
    notes_res = resolve_notes_dir(effective_cfg, previous_dir=prev_res.notes_dir)
    active_env = get_active_env_overrides()
    return {
        "ok": True,
        "settings": sanitize_config_for_ui(effective_cfg),
        "notes_dir_info": notes_res.to_dict(),
        "env_overrides": [f"{sec}.{key}" for sec, key in active_env],
    }


@router.post("/settings/test-llm")
def api_test_llm(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    client = LLMClient(rt.config().get("llm"))
    return client.test_connection()


@router.get("/providers")
def api_get_providers(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    return rt.providers()


@router.put("/providers")
def api_update_providers(req: ProvidersUpdateRequest, rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    doc = {
        "schema_version": 2,
        "providers": req.providers,
        "opds_catalogs": req.opds_catalogs,
        "local_library_dirs": [d.strip() for d in req.local_library_dirs if d.strip()],
    }
    try:
        validated_providers, warnings = validate_providers_config(doc)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    doc["providers"] = validated_providers
    saved = save_providers_config(rt.paths, doc)
    return {"ok": True, "providers_doc": saved, "warnings": warnings}


@router.post("/demo/reset")
def api_demo_reset(rt: AppRuntime = Depends(get_runtime)) -> dict[str, Any]:
    if not rt.demo_mode:
        raise HTTPException(status_code=403, detail="仅演示模式允许重置示例书房，个人书库未更改。")
    try:
        res = seed_demo_library(rt.repo, force_reset=True, demo_paths=rt.paths)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="无法确认演示书库独立存放，已取消重置。") from exc
    clear_ignored_books(rt.paths)
    return {"ok": True, **res}
