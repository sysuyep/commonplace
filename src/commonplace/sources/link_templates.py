"""升级版直链模板引擎（Schema v2，向后兼容 v1）：仅做书目网址拼接与校验，不发起爬虫或下载。"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote, urlparse

from .title_normalizer import clean_book_title, parse_isbn_pair

TEMPLATE_FIELDS = {"isbn", "isbn10", "isbn13", "title", "title_clean", "author", "publisher"}


def validate_providers_config(config: Any) -> tuple[list[dict[str, Any]], list[str]]:
    if not isinstance(config, dict) or not isinstance(config.get("providers"), list):
        raise ValueError("配置中缺少 providers 数组。")
    providers: list[dict[str, Any]] = []
    warnings: list[str] = []

    for index, raw in enumerate(config["providers"], start=1):
        if not isinstance(raw, dict):
            raise ValueError(f"第 {index} 条检索源配置必须是对象。")
        name = str(raw.get("name") or "").strip()
        template = str(raw.get("url_template") or "").strip()
        fallback = str(raw.get("fallback_url_template") or "").strip()
        enabled = raw.get("enabled") is True
        category = str(raw.get("category") or "自定义检索源").strip()
        pid = str(raw.get("id") or f"provider_{index}").strip()

        if not name and not template and not enabled:
            warnings.append(f"第 {index} 条配置为空白禁用槽位。")
            continue
        if not name:
            raise ValueError(f"第 {index} 条检索源缺少名称（name）。")
        if not template:
            raise ValueError(f"检索源「{name}」缺少网址模板（url_template）。")

        for field_name, tmpl in (("url_template", template), ("fallback_url_template", fallback)):
            if not tmpl:
                continue
            parsed = urlparse(tmpl)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError(f"检索源「{name}」的 {field_name} 必须是绝对 http:// 或 https:// 地址。")
            fields = set(re.findall(r"\{([a-zA-Z0-9_]+)\}", tmpl))
            unknown = fields - TEMPLATE_FIELDS
            if unknown:
                raise ValueError(f"检索源「{name}」使用了不支持的占位符：{', '.join(sorted(unknown))}。")
            if not fields:
                raise ValueError(f"检索源「{name}」的 {field_name} 至少需要包含一个占位符。")

        providers.append(
            {
                "id": pid,
                "name": name,
                "category": category,
                "enabled": enabled,
                "url_template": template,
                "fallback_url_template": fallback,
            }
        )
    return providers, warnings


def build_lookup_links(
    providers: list[dict[str, Any]],
    *,
    title: str = "",
    author: str = "",
    publisher: str = "",
    isbn: str = "",
    isbn13: str = "",
    isbn10: str = "",
) -> dict[str, Any]:
    """
    依据书目元数据与本地配置的直链模板生成跳转链接。
    - 存在有效 ISBN 时优先套用 url_template；
    - 缺少 ISBN 且主模板依赖 ISBN 字段时，自动切换至 fallback_url_template（按清洗后主书名检索）。
    """
    parsed_13, parsed_10 = parse_isbn_pair(isbn13 or isbn or isbn10)
    final_isbn13 = parsed_13 or isbn13.strip()
    final_isbn10 = parsed_10 or isbn10.strip()
    final_isbn = final_isbn13 or final_isbn10
    clean_title = clean_book_title(title, author=author) or title.strip()

    values = {
        "isbn": final_isbn,
        "isbn10": final_isbn10,
        "isbn13": final_isbn13,
        "title": title.strip(),
        "title_clean": clean_title,
        "author": author.strip(),
        "publisher": publisher.strip(),
    }
    encoded = {key: quote(val, safe="") for key, val in values.items()}

    links: list[dict[str, Any]] = []
    skipped: list[str] = []

    for provider in providers:
        if not provider.get("enabled"):
            continue
        primary = str(provider.get("url_template") or "")
        fallback = str(provider.get("fallback_url_template") or "")
        primary_fields = set(re.findall(r"\{([a-zA-Z0-9_]+)\}", primary))
        needs_isbn = bool(primary_fields & {"isbn", "isbn10", "isbn13"})

        chosen_template = primary
        used_fallback = False
        if needs_isbn and not all(values.get(f) for f in (primary_fields & {"isbn", "isbn10", "isbn13"})):
            if fallback:
                chosen_template = fallback
                used_fallback = True
            else:
                skipped.append(f"{provider['name']}（当前书籍缺少 ISBN 且未配置回退模板）")
                continue

        chosen_fields = set(re.findall(r"\{([a-zA-Z0-9_]+)\}", chosen_template))
        if not any(values.get(f) for f in chosen_fields):
            skipped.append(f"{provider['name']}（书目信息不足）")
            continue

        links.append(
            {
                "id": provider.get("id", ""),
                "name": provider["name"],
                "category": provider.get("category", "自定义检索源"),
                "url": chosen_template.format(**encoded),
                "used_fallback": used_fallback,
            }
        )

    return {
        "book": values,
        "links": links,
        "skipped": skipped,
    }
