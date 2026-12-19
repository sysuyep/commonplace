"""L4 纸质书拍照与语音想法接入器（支持多模态视觉识别或离线录入）。"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

from .._http import http_request_json
from ..ingestors.base import evidence_fingerprint, score_ambiguity, stable_hash
from ..storage.repository import LibraryRepository


def ocr_book_page_via_llm(
    image_bytes: bytes,
    *,
    mime_type: str,
    llm_config: dict[str, Any],
) -> str:
    """使用用户配置的兼容视觉大模型提取纸质书拍照页或阅读器截图文字。"""
    api_key = str(llm_config.get("api_key") or "").strip()
    base_url = str(llm_config.get("base_url") or "https://api.openai.com/v1").rstrip("/")
    model = str(llm_config.get("model") or "gpt-4o-mini").strip()
    if not api_key:
        raise ValueError("尚未配置模型 API 密钥，无法执行图像文字识别；请先配置模型密钥或直接粘贴文字。")

    b64 = base64.b64encode(image_bytes).decode("ascii")
    payload = {
        "model": model,
        "temperature": 0.0,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "请准确抄录图片中的书籍正文或批注文字，保持自然分段，不要添加任何多余解释或总结。",
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{b64}"},
                    },
                ],
            }
        ],
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    resp = http_request_json(
        "POST",
        f"{base_url}/chat/completions",
        headers=headers,
        payload=payload,
        timeout=float(llm_config.get("timeout_seconds", 90)),
    )
    resp.raise_for_status()
    data = resp.json()
    return str(data["choices"][0]["message"]["content"]).strip()


def record_paper_book_capture(
    repo: LibraryRepository,
    *,
    book_id: str,
    quote_text: str,
    thought_text: str = "",
    chapter_title: str = "纸质书摘录",
    page_location: str = "",
    surrounding_context: str = "",
) -> dict[str, Any]:
    """将纸质书拍照识别出的原文与口述想法一并写入证据层和 L4 语境层。"""
    clean_quote = (quote_text or "").strip()
    clean_thought = (thought_text or "").strip()
    if not (clean_quote or clean_thought):
        raise ValueError("原文和想法不能同时为空。")

    uid = f"paper:{stable_hash(book_id, chapter_title, page_location, clean_quote[:64], clean_thought[:48])}"
    fp = evidence_fingerprint(
        kind="thought" if clean_thought else "highlight",
        chapter_title=chapter_title,
        quote_text=clean_quote,
        thought_text=clean_thought,
        location=page_location,
    )
    diff = repo.upsert_evidence_batch(
        book_id,
        [
            {
                "chapter_title": chapter_title,
                "kind": "thought" if clean_thought else "highlight",
                "source_uid": uid,
                "quote_text": clean_quote,
                "thought_text": clean_thought,
                "location": page_location,
                "fingerprint": fp,
                "ambiguity_score": score_ambiguity(clean_quote, clean_thought),
            }
        ],
    )
    ev_id = (diff["added_ids"] or diff["modified_ids"] or [None])[0]
    ctx_block = None
    if surrounding_context.strip():
        ctx_block = repo.add_context_block(
            book_id=book_id,
            evidence_id=ev_id,
            context_level="L4_photo_voice",
            source_label=f"纸质书拍照语境｜{page_location or chapter_title}",
            content_text=surrounding_context.strip(),
        )
    return {"evidence_id": ev_id, "context_block": ctx_block}
