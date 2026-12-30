"""第三批回归测试：延展研究展示、未知出版社留空、封面安全校验与连续节标题间距。"""

from __future__ import annotations

import base64
import json
import struct
import subprocess
import zlib
from pathlib import Path

from commonplace.gallery import (
    build_gallery_from_repo,
    build_gallery_from_vault,
    render_gallery_html,
)
from commonplace.storage import Database, LibraryRepository


def _make_valid_png(rgb: tuple[int, int, int] = (32, 84, 142)) -> bytes:
    """构造最小合法 2x2 真彩 PNG 字节流。"""
    width, height = 2, 2
    r, g, b = rgb
    raw_scanlines = b"".join(b"\x00" + bytes([r, g, b]) * width for _ in range(height))

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(raw_scanlines)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def _make_valid_jpeg() -> bytes:
    """读取随仓自带的真实 JPEG 封面作为合法 JPEG 测试样本。"""
    demo_jpg = Path(__file__).resolve().parent.parent / "src" / "commonplace" / "assets" / "demo_covers" / "munger.jpg"
    return demo_jpg.read_bytes()


def _eval_offline_html_render(html: str, js_snippet: str) -> dict:
    """在隔离 Node 沙箱中执行离线 HTML 内嵌渲染脚本，验证真实 DOM 片段输出。"""
    marker_start = "<script>\n"
    idx_start = html.rfind(marker_start)
    idx_end = html.rfind("</script>")
    assert idx_start != -1 and idx_end > idx_start
    script_src = html[idx_start + len(marker_start) : idx_end]

    # 剥离末尾自执行初始化调用，仅在沙箱中暴露内部渲染函数
    cut_pos = script_src.rfind('document.querySelectorAll(".nav-tab")')
    assert cut_pos != -1
    lib_src = script_src[:cut_pos]

    runner = f"""
const fakeEl = () => ({{
  hidden: true,
  textContent: "",
  innerHTML: "",
  value: "",
  style: {{ setProperty() {{}} }},
  dataset: {{}},
  classList: {{ add() {{}}, remove() {{}}, toggle() {{}}, contains() {{ return false; }} }},
  addEventListener() {{}},
  querySelectorAll() {{ return []; }},
  querySelector() {{ return null; }},
  closest() {{ return null; }},
  getBoundingClientRect() {{ return {{ left: 0, top: 0, width: 100, height: 40, bottom: 40 }}; }},
}});
const document = {{
  getElementById() {{ return fakeEl(); }},
  querySelectorAll() {{ return []; }},
  addEventListener() {{}},
  fonts: null,
}};
const window = {{
  innerWidth: 1280,
  innerHeight: 800,
  addEventListener() {{}},
  scrollTo() {{}},
}};
const requestAnimationFrame = () => 0;
const cancelAnimationFrame = () => {{}};
{lib_src}
const __result = (() => {{
{js_snippet}
}})();
process.stdout.write(JSON.stringify(__result));
"""
    proc = subprocess.run(
        ["node", "-e", runner],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    assert proc.returncode == 0, f"Node eval failed: {proc.stderr}"
    return json.loads(proc.stdout)


def test_research_markdown_passthrough_and_offline_html_rendering(tmp_path: Path) -> None:
    """验证 vault/repo 均透传 research_markdown，离线 HTML 完整渲染延展研究且无内容时不渲染空壳。"""
    unique_marker = "UNIQUE_RESEARCH_TOKEN_98472"
    vault = tmp_path / "vault_research"
    vault.mkdir(parents=True)

    (vault / "星图航行手记.md").write_text(
        f"""---
title: 星图航行手记
author: 测试作者甲
finishedAt: 2026-04-01
---

# 星图航行手记

## 全书回顾

本书探讨航海定位仪器的演进历程。

## 重点内容与思考

### 1. 经度测定的制度激励

时间计量精度的突破改变了远洋贸易格局。

## 延展研究

### 档案溯源与版本考证

{unique_marker}：经对比皇家学会通信档案，早期方案长期受限于海上温差。

- 要点一：精密摆钟在摇晃船体上误差显著
- 要点二：月距法依赖高频星历表更新

1. 第一阶段：天文观测主导
2. 第二阶段：机械航海钟成熟

> 引用考证：早期航海日志普遍记录了长达数周的航向漂移。

安全测试：<script>window.__xss_research=1</script> 与 [危险链接](javascript:alert(1)) 以及 [合法参考](https://example.org/ref)
""",
        encoding="utf-8",
    )

    (vault / "无延展笔记书.md").write_text(
        """---
title: 无延展笔记书
author: 测试作者乙
finishedAt: 2026-03-10
---

# 无延展笔记书

## 全书回顾

一本仅包含常规回顾内容的普通笔记。
""",
        encoding="utf-8",
    )

    vault_payload = build_gallery_from_vault(vault, cache_dir=tmp_path / "cache", fetch_online=False)
    by_title = {b["title"]: b for b in vault_payload["books"]}
    assert unique_marker in by_title["星图航行手记"]["research_markdown"]
    assert by_title["无延展笔记书"]["research_markdown"] == ""

    html = render_gallery_html(vault_payload)
    assert unique_marker in html

    rendered = _eval_offline_html_render(
        html,
        """
        const withRes = DATA.books.find((b) => b.title === "星图航行手记");
        const noRes = DATA.books.find((b) => b.title === "无延展笔记书");
        state.bookSubTab = "essay";
        return {
          withResHtml: renderBookDetail(withRes),
          noResHtml: renderBookDetail(noRes),
        };
        """,
    )

    with_res_html = rendered["withResHtml"]
    no_res_html = rendered["noResHtml"]

    assert "延展研究" in with_res_html
    assert unique_marker in with_res_html
    assert "<h3" in with_res_html and "档案溯源与版本考证" in with_res_html
    assert "<ul" in with_res_html and "精密摆钟" in with_res_html
    assert "<ol" in with_res_html and "机械航海钟成熟" in with_res_html
    assert "<blockquote" in with_res_html and "航向漂移" in with_res_html
    assert "<script>window.__xss_research=1</script>" not in with_res_html
    assert "&lt;script&gt;window.__xss_research=1&lt;/script&gt;" in with_res_html
    assert "javascript:alert(1)" not in with_res_html
    assert 'href="https://example.org/ref"' in with_res_html

    # 无延展研究的书不渲染空壳标题或空容器
    assert "延展研究" not in no_res_html
    assert "research-section" not in no_res_html

    # 本地书库模式同样完整透传 research_markdown
    repo = LibraryRepository(Database(tmp_path / "lib.db"))
    repo_marker = "REPO_RESEARCH_MARKER_55123"
    bid1, _ = repo.upsert_book(
        {
            "id": "repo_res_1",
            "title": "书库延展研究样本",
            "title_clean": "书库延展研究样本",
            "author": "作者丙",
            "research_markdown": f"### 外部背景\n\n{repo_marker}",
        }
    )
    bid2, _ = repo.upsert_book(
        {
            "id": "repo_res_2",
            "title": "书库无延展样本",
            "title_clean": "书库无延展样本",
            "author": "作者丁",
        }
    )
    repo.upsert_evidence_batch(
        bid1,
        [{"source_uid": "u1", "chapter_title": "第一章", "quote_text": "样本摘录一。", "fingerprint": "fp1"}],
    )
    repo.upsert_evidence_batch(
        bid2,
        [{"source_uid": "u2", "chapter_title": "第一章", "quote_text": "样本摘录二。", "fingerprint": "fp2"}],
    )
    repo_payload = build_gallery_from_repo(repo, cache_dir=tmp_path / "cache2", fetch_online=False)
    repo_by_id = {b["id"]: b for b in repo_payload["books"]}
    assert repo_marker in repo_by_id[bid1]["research_markdown"]
    assert repo_by_id[bid2]["research_markdown"] == ""


def test_unknown_publisher_stays_empty_in_vault_and_repo(tmp_path: Path) -> None:
    """验证未知出版社在单书与思辨书单中均保持为空字符串，不套用固定默认出版社。"""
    vault = tmp_path / "vault_pub"
    vault.mkdir(parents=True)
    (vault / "无出版社虚构书.md").write_text(
        """---
title: 无出版社虚构书
author: 虚构作者
---

# 无出版社虚构书

## 全书回顾

用于检验未知出版社是否保持留空。
""",
        encoding="utf-8",
    )
    (vault / "思辨书单.md").write_text(
        """# 思辨书单

## 未知出版方的对照书

- 作者：对照作者
- 推荐理由：检验思辨书单在缺少出版社字段时不虚构出版社。
""",
        encoding="utf-8",
    )

    vault_payload = build_gallery_from_vault(vault, cache_dir=tmp_path / "cache_v", fetch_online=False)
    assert vault_payload["books"][0]["publisher"] == ""
    assert vault_payload["extended_books"][0]["publisher"] == ""

    # 本地书库模式：单书与年度回顾反方书单未提供出版社时均留空（不套用中信出版社/机械工业出版社）
    repo = LibraryRepository(Database(tmp_path / "pub_lib.db"))
    bid, _ = repo.upsert_book(
        {
            "id": "pub_b1",
            "title": "书库未知出版社书",
            "title_clean": "书库未知出版社书",
            "author": "书库作者",
        }
    )
    repo.upsert_evidence_batch(
        bid,
        [{"source_uid": "p1", "chapter_title": "第一章", "quote_text": "未知出版社样本摘录。", "fingerprint": "pfp1"}],
    )
    repo.save_annual_checkup(
        {
            "period_label": "2026",
            "book_ids": [bid],
            "report": {
                "anti_echo_reading_list": [
                    {
                        "title": "无出版社延伸书",
                        "author": "延伸作者甲",
                        "challenges_assumption": "挑战单一视角",
                        "why_recommended": "补充反例证据",
                    },
                    {
                        "title": "漫步华尔街",
                        "author": "伯顿·马尔基尔",
                        "challenges_assumption": "挑战主动选股",
                        "why_recommended": "补充指数投资视角",
                    },
                ]
            },
        }
    )

    repo_payload = build_gallery_from_repo(repo, cache_dir=tmp_path / "cache_r", fetch_online=False)
    assert repo_payload["books"][0]["publisher"] == ""
    for ext in repo_payload["extended_books"]:
        assert ext["publisher"] == "", f"unexpected fabricated publisher for {ext['title']}: {ext['publisher']!r}"


def test_cover_magic_bytes_validation_sanitization_and_attr_escaping(tmp_path: Path) -> None:
    """验证合法 PNG/JPEG 封面正确内嵌，非法/伪装/危险协议封面安全降级且 HTML 属性完整转义。"""
    vault = tmp_path / "vault_covers"
    covers_dir = vault / "covers"
    covers_dir.mkdir(parents=True)

    valid_png = _make_valid_png((24, 96, 132))
    valid_jpg = _make_valid_jpeg()
    (covers_dir / "合法PNG书.png").write_bytes(valid_png)
    (covers_dir / "合法JPEG书.jpg").write_bytes(valid_jpg)
    # 伪装扩展名：HTML 与 SVG 伪装为 .jpg/.png，以及截断损坏的 PNG
    (covers_dir / "伪装HTML书.jpg").write_text("<html><body><script>alert(1)</script></body></html>", encoding="utf-8")
    (covers_dir / "伪装SVG书.png").write_text('<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"></svg>', encoding="utf-8")
    (covers_dir / "损坏文件书.png").write_bytes(b"\x89PNG\r\n\x1a\ncorrupted-truncated")

    for name in ("合法PNG书", "合法JPEG书", "伪装HTML书", "伪装SVG书", "损坏文件书"):
        (vault / f"{name}.md").write_text(
            f"---\ntitle: {name}\nauthor: 封面测试作者\n---\n\n# {name}\n\n## 全书回顾\n\n封面安全测试。\n",
            encoding="utf-8",
        )

    payload = build_gallery_from_vault(vault, cache_dir=tmp_path / "cache_cov", fetch_online=False)
    by_title = {b["title"]: b for b in payload["books"]}

    expected_png_uri = "data:image/png;base64," + base64.b64encode(valid_png).decode("ascii")
    expected_jpg_uri = "data:image/jpeg;base64," + base64.b64encode(valid_jpg).decode("ascii")
    assert by_title["合法PNG书"]["cover"] == expected_png_uri
    assert by_title["合法JPEG书"]["cover"] == expected_jpg_uri

    # 伪装 HTML / SVG / 损坏文件必须被拒绝并降级为默认排版封面，绝不编码原始伪装内容
    for bad_name in ("伪装HTML书", "伪装SVG书", "损坏文件书"):
        cov = by_title[bad_name]["cover"]
        assert cov.startswith("data:image/svg+xml;base64,")
        decoded = base64.b64decode(cov.split(",", 1)[1]).decode("utf-8")
        assert "READING GALLERY" in decoded
        assert "alert(1)" not in decoded
        assert "<script" not in decoded
        assert by_title[bad_name]["cover_watermark"] == ""

    # 直接构造含非法协议、伪造 data URI、属性注入的 payload 输入至 render_gallery_html
    malicious_payload = {
        "source_mode": "vault",
        "source_label": "安全测试",
        "vault_dir": str(vault),
        "books": [
            {
                "id": "bad_proto",
                "title": '危险标题"\'><img src=x onerror=alert(1)>',
                "subtitle": "",
                "author": "测试作者",
                "translator": "",
                "publisher": "",
                "source_file": "test.md",
                "highlight_count": 0,
                "note_count": 0,
                "read_date": "2026-04-01",
                "one_liner": "",
                "related_comparison_id": None,
                "summary_paras": [],
                "sections": [],
                "highlights": [],
                "research_markdown": "",
                "ribbon_deep": "30, 75, 122",
                "ribbon_mid": "45, 95, 150",
                "ribbon_tint": "180, 210, 245",
                "tint_hex": "#DCE5F0",
                "tint_rgb": "220, 229, 240",
                "accent": "#1E4B7A",
                "cover": "javascript:alert('xss')",
                "cover_watermark": "javascript:alert('wm')",
                "douban_url": "javascript:alert('douban')",
                "weread_url": "javascript:alert('weread')",
            },
            {
                "id": "bad_fake_png",
                "title": "伪造Base64书",
                "subtitle": "",
                "author": "测试作者",
                "translator": "",
                "publisher": "",
                "source_file": "test2.md",
                "highlight_count": 0,
                "note_count": 0,
                "read_date": "2026-04-01",
                "one_liner": "",
                "related_comparison_id": None,
                "summary_paras": [],
                "sections": [],
                "highlights": [],
                "research_markdown": "",
                "ribbon_deep": "30, 75, 122",
                "ribbon_mid": "45, 95, 150",
                "ribbon_tint": "180, 210, 245",
                "tint_hex": "#DCE5F0",
                "tint_rgb": "220, 229, 240",
                "accent": "#1E4B7A",
                "cover": "data:image/png;base64," + base64.b64encode(b"<html>not a png</html>").decode("ascii"),
                "cover_watermark": "data:image/svg+xml;base64," + base64.b64encode(b"<svg onload=alert(1)></svg>").decode("ascii"),
                "douban_url": "https://book.douban.com/subject/12345/",
                "weread_url": "",
            },
            {
                "id": "good_png",
                "title": "合法嵌入书",
                "subtitle": "",
                "author": "测试作者",
                "translator": "",
                "publisher": "",
                "source_file": "test3.md",
                "highlight_count": 0,
                "note_count": 0,
                "read_date": "2026-04-01",
                "one_liner": "",
                "related_comparison_id": None,
                "summary_paras": [],
                "sections": [],
                "highlights": [],
                "research_markdown": "",
                "ribbon_deep": "30, 75, 122",
                "ribbon_mid": "45, 95, 150",
                "ribbon_tint": "180, 210, 245",
                "tint_hex": "#DCE5F0",
                "tint_rgb": "220, 229, 240",
                "accent": "#1E4B7A",
                "cover": expected_png_uri,
                "cover_watermark": "",
                "douban_url": "https://book.douban.com/subject/67890/",
                "weread_url": "",
            },
        ],
        "comparisons": [],
        "extended_books": [
            {
                "title": "伪造延伸书",
                "subtitle": "",
                "author": "作者",
                "publisher": "",
                "against_books": [],
                "challenges": "",
                "reason": "",
                "ribbon_deep": "30, 75, 122",
                "ribbon_mid": "45, 95, 150",
                "tint_hex": "#DCE5F0",
                "tint_rgb": "220, 229, 240",
                "accent": "#1E4B7A",
                "cover": "data:text/html;base64," + base64.b64encode(b"<script>alert(9)</script>").decode("ascii"),
                "douban_url": "javascript:alert('ext')",
                "weread_url": "https://weread.qq.com/",
            }
        ],
    }

    html = render_gallery_html(malicious_payload)
    assert "javascript:alert(" not in html

    rendered = _eval_offline_html_render(
        html,
        """
        return {
          shelfHtml: renderShelf(),
          detailHtml: renderBookDetail(DATA.books[0]),
          extHtml: renderExtended(),
          goodCover: DATA.books[2].cover,
          badProtoCover: DATA.books[0].cover,
          badProtoWm: DATA.books[0].cover_watermark,
          fakePngCover: DATA.books[1].cover,
          fakePngWm: DATA.books[1].cover_watermark,
        };
        """,
    )

    assert rendered["goodCover"] == expected_png_uri
    assert rendered["badProtoCover"].startswith("data:image/svg+xml;base64,")
    assert rendered["badProtoWm"] == ""
    assert rendered["fakePngCover"].startswith("data:image/svg+xml;base64,")
    assert rendered["fakePngWm"] == ""

    for frag in (rendered["shelfHtml"], rendered["detailHtml"], rendered["extHtml"]):
        assert "javascript:" not in frag
        assert "<img src=x onerror=alert(1)>" not in frag
    assert "&#39;" in rendered["detailHtml"] or "&quot;" in rendered["detailHtml"]


def test_offline_html_includes_consecutive_chapter_head_spacing_css(tmp_path: Path) -> None:
    """验证离线 HTML 样式包含连续章节块与下一节标题的上间距规则。"""
    payload = {
        "source_mode": "vault",
        "source_label": "样式测试",
        "vault_dir": str(tmp_path),
        "books": [],
        "comparisons": [],
        "extended_books": [],
    }
    html = render_gallery_html(payload)
    assert ".essay-subblock + .chapter-head" in html


def test_offline_html_readonly_pill_and_narrow_topbar_css(tmp_path: Path) -> None:
    """验证离线单文件页仅展示极轻静态「离线快照」标识并具备窄屏顶栏无重叠样式，同时核验网页纯图标设置按钮契约。"""
    vault = tmp_path / "vault_readonly"
    vault.mkdir(parents=True)
    (vault / "测试样本书.md").write_text(
        "---\ntitle: 测试样本书\nauthor: 测试作者\n---\n\n# 测试样本书\n\n## 全书回顾\n\n用于验证离线页顶栏与只读标识。\n",
        encoding="utf-8",
    )
    payload = build_gallery_from_vault(vault, cache_dir=tmp_path / "cache", fetch_online=False)
    payload["source_label"] = "书库 / 阅读"
    html = render_gallery_html(payload)

    assert '<span class="source-pill" id="sourcePillText" title="单文件离线只读快照">离线快照</span>' in html
    assert "cursor: default;" in html
    assert "离线只读 · " not in html
    assert "source-pill-dot" not in html
    assert "grid-template-columns: auto minmax(0, 1fr);" in html
    assert ".brand svg { width: 22px; height: 22px; }" in html
    assert ".nav { min-width: 0; justify-content: flex-end; gap: 12px; }" in html

    repo_root = Path(__file__).resolve().parent.parent
    styles_css = (repo_root / "web" / "src" / "styles.css").read_text(encoding="utf-8")
    app_tsx = (repo_root / "web" / "src" / "App.tsx").read_text(encoding="utf-8")
    folder_modal_tsx = (repo_root / "web" / "src" / "components" / "FolderModal.tsx").read_text(encoding="utf-8")

    assert "grid-template-columns: auto minmax(0, 1fr) auto;" in styles_css
    assert ".book-action-card" in styles_css
    assert ".source-trigger-icon" in styles_css
    assert ".topbar-mode-tag" in styles_css
    assert ".source-trigger-label" not in styles_css
    assert ".sync-dot" not in styles_css
    assert ".folder-path-input" in styles_css
    assert ".modal-header.is-scrolled" in styles_css
    assert ".dir-notice-summary" in styles_css
    assert ".folder-textarea" not in styles_css
    assert ".modal-footer-note" not in styles_css
    assert 'title="书库设置"' in app_tsx and 'aria-label="书库设置"' in app_tsx
    assert "source-trigger-label" not in app_tsx and "sync-dot" not in app_tsx
    assert "书库设置与已隐藏书目管理" not in app_tsx
    assert 'className="topbar-mode-tag"' in app_tsx and "示例书房" in app_tsx
    assert "onClose=" in app_tsx and "book-action-card" in app_tsx
    assert "右上角书库设置" in app_tsx
    assert "!saving && !restoringKey" in folder_modal_tsx
    assert 'type="text"' in folder_modal_tsx and 'className="folder-path-input"' in folder_modal_tsx
    assert "<textarea" not in folder_modal_tsx and "folder-textarea" not in folder_modal_tsx
    assert "folder-input-clear" in folder_modal_tsx
    assert "is-scrolled" in folder_modal_tsx
    assert '<details className="dir-notice"' in folder_modal_tsx
    assert "导出与看板读取共用此目录，不再额外拼接子文件夹。" in folder_modal_tsx
    assert "切回默认书库" in folder_modal_tsx and "保存设置" in folder_modal_tsx
    assert "打开单文件离线网页" not in folder_modal_tsx
    assert "standalone.html" not in folder_modal_tsx
    assert "配置本地阅读笔记文件夹，或恢复已隐藏的书目。" not in folder_modal_tsx
