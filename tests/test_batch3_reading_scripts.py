"""第三批阅读脚本与文档契约离线回归测试（全部使用虚构样例与临时目录）。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
BOOK_INGEST = REPO_ROOT / "scripts" / "book_ingest.py"
ALIGN_WEREAD = REPO_ROOT / "scripts" / "align_weread.py"
BUILD_CONTEXT = REPO_ROOT / "scripts" / "build_context.py"
SEARCH_BOOK = REPO_ROOT / "scripts" / "search_book.py"


def build_synthetic_epub(
    epub_path: Path,
    *,
    title: str = "系统思考虚构样例",
    author: str = "测试作者",
    opf_path: str = "OEBPS/OPF/content.opf",
    chapters: list[tuple[str, str, str]],
) -> Path:
    """构造虚构 EPUB 压缩包。

    chapters: list of (item_id, manifest_href_relative_to_opf, zip_member_path, xhtml_body)
    这里接受 (item_id, manifest_href, zip_path, xhtml_content) 四元组或三元组。
    """
    container_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="{opf_path}" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""
    manifest_items = []
    spine_items = []
    for item_id, manifest_href, _zip_path, _body in chapters:
        manifest_items.append(
            f'    <item id="{item_id}" href="{manifest_href}" media-type="application/xhtml+xml"/>'
        )
        spine_items.append(f'    <itemref idref="{item_id}"/>')
    opf_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:title>{title}</dc:title>
    <dc:creator>{author}</dc:creator>
    <dc:language>zh-CN</dc:language>
  </metadata>
  <manifest>
{chr(10).join(manifest_items)}
  </manifest>
  <spine>
{chr(10).join(spine_items)}
  </spine>
</package>
"""
    with zipfile.ZipFile(epub_path, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip")
        archive.writestr("META-INF/container.xml", container_xml)
        archive.writestr(opf_path, opf_xml)
        for _item_id, _manifest_href, zip_path, body in chapters:
            archive.writestr(zip_path, body)
    return epub_path


def run_script(script: Path, args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(script), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


class EbookParserRegressionTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_epub_void_tags_relative_paths_and_spine_order(self) -> None:
        epub = build_synthetic_epub(
            self.root / "sample.epub",
            opf_path="OEBPS/OPF/content.opf",
            chapters=[
                (
                    "ch1",
                    "../Text/ch01.xhtml",
                    "OEBPS/Text/ch01.xhtml",
                    """<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><body>
<h1>第1章 起步</h1>
<p>第一段前句<br>第一段后句</p>
<p>第二段图文前<img src="../Images/fig1.png" alt="示意图">图文后</p>
<p>第三段自闭合前<img src="../Images/fig2.png" />自闭合后</p>
<p>第四段其他空标签<hr><wbr><input type="hidden">末尾独立段落</p>
</body></html>
""",
                ),
                (
                    "ch2",
                    "../Text/ch02.xhtml#sec1",
                    "OEBPS/Text/ch02.xhtml",
                    """<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><body>
<h1>第2章 展开</h1>
<p>第二章首段包含检索锚点甲并且有<br/>自闭合换行。</p>
<p>第二章次段独立成段且保留完整表述。</p>
</body></html>
""",
                ),
                (
                    "ch10",
                    "../Text/ch10.xhtml",
                    "OEBPS/Text/ch10.xhtml",
                    """<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><body>
<h1>第10章 总结</h1>
<p>第十章首段包含检索锚点甲且应排在第二章之后。</p>
<p>第十章末段收尾结论清晰独立。</p>
</body></html>
""",
                ),
            ],
        )

        cache_root = self.root / "cache"
        ingest_res = run_script(
            BOOK_INGEST,
            [str(epub), "--cache-root", str(cache_root)],
            cwd=self.root,
        )
        self.assertEqual(ingest_res.returncode, 0, ingest_res.stderr)
        ingest_data = json.loads(ingest_res.stdout)
        self.assertTrue(ingest_data["ok"])
        self.assertEqual(ingest_data["quality"]["missing_spine_items"], 0)
        self.assertEqual(ingest_data["quality"]["paragraph_count"], 8)

        paragraphs_path = Path(ingest_data["paragraphs"])
        paragraphs = [
            json.loads(line)
            for line in paragraphs_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(paragraphs), 8)
        self.assertEqual(
            [item["text"] for item in paragraphs],
            [
                "第一段前句\n第一段后句",
                "第二段图文前图文后",
                "第三段自闭合前自闭合后",
                "第四段其他空标签末尾独立段落",
                "第二章首段包含检索锚点甲并且有\n自闭合换行。",
                "第二章次段独立成段且保留完整表述。",
                "第十章首段包含检索锚点甲且应排在第二章之后。",
                "第十章末段收尾结论清晰独立。",
            ],
        )
        self.assertEqual(
            [(item["chapter_seq"], item["chapter"]) for item in paragraphs],
            [
                (1, "第1章 起步"),
                (1, "第1章 起步"),
                (1, "第1章 起步"),
                (1, "第1章 起步"),
                (2, "第2章 展开"),
                (2, "第2章 展开"),
                (3, "第10章 总结"),
                (3, "第10章 总结"),
            ],
        )

        bookmarks_path = self.root / "bookmarks.json"
        bookmarks_path.write_text(
            json.dumps(
                {
                    "book": {"title": "系统思考虚构样例", "author": "测试作者"},
                    "chapters": [
                        {"chapterUid": 1, "title": "第1章 起步"},
                        {"chapterUid": 2, "title": "第2章 展开"},
                        {"chapterUid": 10, "title": "第10章 总结"},
                    ],
                    "updated": [
                        {"bookmarkId": "bm-1", "chapterUid": 1, "markText": "第二段图文前图文后"},
                        {"bookmarkId": "bm-2", "chapterUid": 2, "markText": "第二章次段独立成段且保留完整表述。"},
                        {"bookmarkId": "bm-10", "chapterUid": 10, "markText": "第十章末段收尾结论清晰独立。"},
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        alignment_path = self.root / "alignment.json"
        align_res = run_script(
            ALIGN_WEREAD,
            [
                "--manifest",
                ingest_data["manifest"],
                "--paragraphs",
                ingest_data["paragraphs"],
                "--bookmarks",
                str(bookmarks_path),
                "--out",
                str(alignment_path),
            ],
            cwd=self.root,
        )
        self.assertEqual(align_res.returncode, 0, align_res.stderr)
        align_data = json.loads(align_res.stdout)
        self.assertEqual(align_data["edition_status"], "confirmed")
        self.assertEqual(align_data["matched_count"], 3)

        context_md = self.root / "context.md"
        ctx_res = run_script(
            BUILD_CONTEXT,
            [
                "--paragraphs",
                ingest_data["paragraphs"],
                "--alignment",
                str(alignment_path),
                "--before",
                "1",
                "--after",
                "1",
                "--out",
                str(context_md),
            ],
            cwd=self.root,
        )
        self.assertEqual(ctx_res.returncode, 0, ctx_res.stderr)
        md_text = context_md.read_text(encoding="utf-8")
        pos_1 = md_text.index("## 第1章 起步")
        pos_2 = md_text.index("## 第2章 展开")
        pos_10 = md_text.index("## 第10章 总结")
        self.assertLess(pos_1, pos_2)
        self.assertLess(pos_2, pos_10)

        search_res = run_script(
            SEARCH_BOOK,
            [
                "--index",
                ingest_data["index"],
                "--query",
                "检索锚点甲",
                "--context",
                "1",
            ],
            cwd=self.root,
        )
        self.assertEqual(search_res.returncode, 0, search_res.stderr)
        search_data = json.loads(search_res.stdout)
        self.assertEqual(search_data["count"], 2)
        self.assertEqual(
            [(item["chapter_seq"], item["chapter"]) for item in search_data["results"]],
            [(2, "第2章 展开"), (3, "第10章 总结")],
        )
        for item in search_data["results"]:
            self.assertTrue(all(ctx["chapter_seq"] == item["chapter_seq"] for ctx in item["context"]))

    def test_search_book_isolates_same_title_chapters_by_chapter_seq(self) -> None:
        epub = build_synthetic_epub(
            self.root / "same_title.epub",
            opf_path="OEBPS/content.opf",
            chapters=[
                (
                    "c1",
                    "ch1.xhtml",
                    "OEBPS/ch1.xhtml",
                    """<html xmlns="http://www.w3.org/1999/xhtml"><body>
<h1>插曲</h1>
<p>第一处插曲包含核心词句测试一。</p>
</body></html>""",
                ),
                (
                    "c2",
                    "ch2.xhtml",
                    "OEBPS/ch2.xhtml",
                    """<html xmlns="http://www.w3.org/1999/xhtml"><body>
<h1>插曲</h1>
<p>第二处插曲位于独立章节且不应混入前章语境。</p>
</body></html>""",
                ),
            ],
        )
        ingest_res = run_script(
            BOOK_INGEST,
            [str(epub), "--cache-root", str(self.root / "cache")],
            cwd=self.root,
        )
        self.assertEqual(ingest_res.returncode, 0, ingest_res.stderr)
        ingest_data = json.loads(ingest_res.stdout)
        search_res = run_script(
            SEARCH_BOOK,
            ["--index", ingest_data["index"], "--query", "核心词句测试一", "--context", "2"],
            cwd=self.root,
        )
        self.assertEqual(search_res.returncode, 0, search_res.stderr)
        search_data = json.loads(search_res.stdout)
        self.assertEqual(search_data["count"], 1)
        ctx = search_data["results"][0]["context"]
        self.assertEqual(len(ctx), 1)
        self.assertEqual(ctx[0]["chapter_seq"], 1)

    def test_void_tags_do_not_swallow_paragraphs_and_build_context_preserves_spine_order(self) -> None:
        epub = build_synthetic_epub(
            self.root / "void_and_order.epub",
            opf_path="OEBPS/content.opf",
            chapters=[
                (
                    "c1",
                    "ch1.xhtml",
                    "OEBPS/ch1.xhtml",
                    """<html xmlns="http://www.w3.org/1999/xhtml"><body>
<h1>第1章 开篇</h1>
<p>首段甲<br>首段乙</p>
<p>次段含无闭合图片<img src="a.png">次段结尾</p>
<p>第三段必须保持独立。</p>
</body></html>""",
                ),
                (
                    "c2",
                    "ch2.xhtml",
                    "OEBPS/ch2.xhtml",
                    """<html xmlns="http://www.w3.org/1999/xhtml"><body>
<h1>第2章 推进</h1>
<p>第二章独立正文段落。</p>
</body></html>""",
                ),
                (
                    "c10",
                    "ch10.xhtml",
                    "OEBPS/ch10.xhtml",
                    """<html xmlns="http://www.w3.org/1999/xhtml"><body>
<h1>第10章 终篇</h1>
<p>第十章独立正文段落。</p>
</body></html>""",
                ),
            ],
        )
        ingest_res = run_script(
            BOOK_INGEST,
            [str(epub), "--cache-root", str(self.root / "cache")],
            cwd=self.root,
        )
        self.assertEqual(ingest_res.returncode, 0, ingest_res.stderr)
        ingest_data = json.loads(ingest_res.stdout)
        paragraphs = [
            json.loads(line)
            for line in Path(ingest_data["paragraphs"]).read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(paragraphs), 5)
        self.assertEqual(paragraphs[0]["text"], "首段甲\n首段乙")
        self.assertEqual(paragraphs[1]["text"], "次段含无闭合图片次段结尾")
        self.assertEqual(paragraphs[2]["text"], "第三段必须保持独立。")

        alignment_path = self.root / "order_alignment.json"
        alignment_path.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "summary": {"edition_status": "confirmed", "applied": True},
                    "alignments": [
                        {"bookmark_id": "b1", "status": "exact", "score": 1.0, "seq_start": 1, "seq_end": 1, "text": "首段甲"},
                        {"bookmark_id": "b2", "status": "exact", "score": 1.0, "seq_start": 4, "seq_end": 4, "text": "第二章独立正文段落。"},
                        {"bookmark_id": "b10", "status": "exact", "score": 1.0, "seq_start": 5, "seq_end": 5, "text": "第十章独立正文段落。"},
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        out_md = self.root / "ordered_context.md"
        ctx_res = run_script(
            BUILD_CONTEXT,
            [
                "--paragraphs",
                ingest_data["paragraphs"],
                "--alignment",
                str(alignment_path),
                "--before",
                "0",
                "--after",
                "0",
                "--out",
                str(out_md),
            ],
            cwd=self.root,
        )
        self.assertEqual(ctx_res.returncode, 0, ctx_res.stderr)
        md = out_md.read_text(encoding="utf-8")
        self.assertLess(md.index("## 第1章 开篇"), md.index("## 第2章 推进"))
        self.assertLess(md.index("## 第2章 推进"), md.index("## 第10章 终篇"))


class AlignWereadContractTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def _prepare_book_data(
        self,
        *,
        paragraph_count: int,
        matched_highlights: int,
        unmatched_highlights: int,
        manifest_translator: str = "译者甲",
        book_translator: str = "译者甲",
    ) -> tuple[Path, Path, Path]:
        manifest_path = self.root / "manifest.json"
        paragraphs_path = self.root / "paragraphs.jsonl"
        bookmarks_path = self.root / "bookmarks.json"

        manifest_path.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "metadata": {
                        "title": "制度演进虚构样本",
                        "author": "虚构作者",
                        "translator": manifest_translator,
                    },
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        paragraphs = []
        for idx in range(1, paragraph_count + 1):
            chapter_seq = (idx - 1) // 20 + 1
            paragraphs.append(
                {
                    "seq": idx,
                    "chapter_seq": chapter_seq,
                    "chapter": f"第{chapter_seq}章 论题{chapter_seq}",
                    "source": f"OEBPS/Text/ch{chapter_seq:02d}.xhtml",
                    "block_type": "p",
                    "text": f"虚构样本第{idx:03d}段论证制度边界与长期演化机制的完整陈述内容。",
                }
            )
        with paragraphs_path.open("w", encoding="utf-8") as handle:
            for item in paragraphs:
                handle.write(json.dumps(item, ensure_ascii=False) + "\n")

        updated = []
        for idx in range(1, matched_highlights + 1):
            chapter_seq = (idx - 1) // 20 + 1
            updated.append(
                {
                    "bookmarkId": f"bm-hit-{idx:03d}",
                    "chapterUid": chapter_seq,
                    "markText": f"虚构样本第{idx:03d}段论证制度边界与长期演化机制的完整陈述内容。",
                }
            )
        for idx in range(1, unmatched_highlights + 1):
            updated.append(
                {
                    "bookmarkId": f"bm-miss-{idx:03d}",
                    "chapterUid": 1,
                    "markText": f"完全不存在于当前电子书中的另版新增段落编号{idx:03d}。",
                }
            )

        bookmarks_path.write_text(
            json.dumps(
                {
                    "book": {
                        "title": "制度演进虚构样本",
                        "author": "虚构作者",
                        "translator": book_translator,
                    },
                    "chapters": [
                        {"chapterUid": c, "title": f"第{c}章 论题{c}"}
                        for c in range(1, max(2, (paragraph_count - 1) // 20 + 2))
                    ],
                    "updated": updated,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        return manifest_path, paragraphs_path, bookmarks_path

    def test_align_80_highlights_full_coverage_and_idempotent_rerun(self) -> None:
        manifest_path, paragraphs_path, bookmarks_path = self._prepare_book_data(
            paragraph_count=100,
            matched_highlights=80,
            unmatched_highlights=0,
        )
        out_path = self.root / "alignment.json"
        ctx_out = self.root / "contexts.json"

        first = run_script(
            ALIGN_WEREAD,
            [
                "--manifest",
                str(manifest_path),
                "--paragraphs",
                str(paragraphs_path),
                "--bookmarks",
                str(bookmarks_path),
                "--out",
                str(out_path),
                "--context-out",
                str(ctx_out),
                "--before",
                "1",
                "--after",
                "1",
            ],
            cwd=self.root,
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        first_data = json.loads(first.stdout)
        self.assertTrue(first_data["ok"])
        self.assertTrue(first_data["applied"])
        self.assertEqual(first_data["total_evidence"], 80)
        self.assertEqual(first_data["matched_count"], 80)
        self.assertEqual(first_data["context_written_count"], 80)
        self.assertEqual(first_data["uncovered_count"], 0)
        self.assertEqual(first_data["match_rate"], 1.0)
        self.assertEqual(first_data["edition_status"], "confirmed")
        self.assertFalse(first_data["requires_confirmation"])
        self.assertEqual(first_data["created_context_blocks"], 80)
        self.assertEqual(first_data["unchanged_context_blocks"], 0)

        ctx_payload_1 = json.loads(ctx_out.read_text(encoding="utf-8"))
        self.assertEqual(len(ctx_payload_1["items"]), 80)
        self.assertEqual(len({item["bookmark_id"] for item in ctx_payload_1["items"]}), 80)

        second = run_script(
            ALIGN_WEREAD,
            [
                "--manifest",
                str(manifest_path),
                "--paragraphs",
                str(paragraphs_path),
                "--bookmarks",
                str(bookmarks_path),
                "--out",
                str(out_path),
                "--context-out",
                str(ctx_out),
                "--before",
                "1",
                "--after",
                "1",
            ],
            cwd=self.root,
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        second_data = json.loads(second.stdout)
        self.assertTrue(second_data["ok"])
        self.assertTrue(second_data["applied"])
        self.assertEqual(second_data["context_written_count"], 80)
        self.assertEqual(second_data["created_context_blocks"], 0)
        self.assertEqual(second_data["updated_context_blocks"], 0)
        self.assertEqual(second_data["unchanged_context_blocks"], 80)

        ctx_payload_2 = json.loads(ctx_out.read_text(encoding="utf-8"))
        self.assertEqual(len(ctx_payload_2["items"]), 80)
        self.assertEqual(ctx_payload_1["items"], ctx_payload_2["items"])

        report = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(len(report["contexts"]), 80)
        self.assertTrue(all(item["context_written"] and not item["limited_evidence"] for item in report["alignments"]))

    def test_align_partial_65_percent_requires_confirmation_then_writes(self) -> None:
        manifest_path, paragraphs_path, bookmarks_path = self._prepare_book_data(
            paragraph_count=40,
            matched_highlights=13,
            unmatched_highlights=7,
        )
        out_path = self.root / "alignment_partial.json"
        ctx_out = self.root / "contexts_partial.json"

        unconfirmed = run_script(
            ALIGN_WEREAD,
            [
                "--manifest",
                str(manifest_path),
                "--paragraphs",
                str(paragraphs_path),
                "--bookmarks",
                str(bookmarks_path),
                "--out",
                str(out_path),
                "--context-out",
                str(ctx_out),
            ],
            cwd=self.root,
        )
        self.assertEqual(unconfirmed.returncode, 0, unconfirmed.stderr)
        unconfirmed_data = json.loads(unconfirmed.stdout)
        self.assertTrue(unconfirmed_data["ok"])
        self.assertFalse(unconfirmed_data["applied"])
        self.assertEqual(unconfirmed_data["edition_status"], "needs_confirmation")
        self.assertTrue(unconfirmed_data["requires_confirmation"])
        self.assertEqual(unconfirmed_data["total_evidence"], 20)
        self.assertEqual(unconfirmed_data["matched_count"], 13)
        self.assertEqual(unconfirmed_data["context_written_count"], 0)
        self.assertEqual(unconfirmed_data["uncovered_count"], 20)
        self.assertEqual(unconfirmed_data["match_rate"], 0.65)
        self.assertFalse(ctx_out.exists())

        report_unconfirmed = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(report_unconfirmed["contexts"], [])
        self.assertTrue(all(not item["context_written"] for item in report_unconfirmed["alignments"]))

        confirmed = run_script(
            ALIGN_WEREAD,
            [
                "--manifest",
                str(manifest_path),
                "--paragraphs",
                str(paragraphs_path),
                "--bookmarks",
                str(bookmarks_path),
                "--out",
                str(out_path),
                "--context-out",
                str(ctx_out),
                "--confirmed",
            ],
            cwd=self.root,
        )
        self.assertEqual(confirmed.returncode, 0, confirmed.stderr)
        confirmed_data = json.loads(confirmed.stdout)
        self.assertTrue(confirmed_data["ok"])
        self.assertTrue(confirmed_data["applied"])
        self.assertEqual(confirmed_data["edition_status"], "confirmed")
        self.assertFalse(confirmed_data["requires_confirmation"])
        self.assertEqual(confirmed_data["total_evidence"], 20)
        self.assertEqual(confirmed_data["matched_count"], 13)
        self.assertEqual(confirmed_data["context_written_count"], 13)
        self.assertEqual(confirmed_data["uncovered_count"], 7)
        self.assertTrue(ctx_out.exists())
        self.assertEqual(len(json.loads(ctx_out.read_text(encoding="utf-8"))["items"]), 13)

        report_confirmed = json.loads(out_path.read_text(encoding="utf-8"))
        unmatched_items = [item for item in report_confirmed["alignments"] if item["status"] == "unmatched"]
        self.assertEqual(len(unmatched_items), 7)
        for item in unmatched_items:
            self.assertFalse(item["context_written"])
            self.assertTrue(item["limited_evidence"])
            self.assertIn("依据有限", item["basis_note"])

    def test_align_translator_difference_requires_confirmation(self) -> None:
        manifest_path, paragraphs_path, bookmarks_path = self._prepare_book_data(
            paragraph_count=20,
            matched_highlights=10,
            unmatched_highlights=0,
            manifest_translator="译者甲",
            book_translator="译者乙",
        )
        out_path = self.root / "alignment_diff.json"
        ctx_out = self.root / "contexts_diff.json"

        first = run_script(
            ALIGN_WEREAD,
            [
                "--manifest",
                str(manifest_path),
                "--paragraphs",
                str(paragraphs_path),
                "--bookmarks",
                str(bookmarks_path),
                "--out",
                str(out_path),
                "--context-out",
                str(ctx_out),
            ],
            cwd=self.root,
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        data = json.loads(first.stdout)
        self.assertEqual(data["edition_status"], "needs_confirmation")
        self.assertTrue(data["requires_confirmation"])
        self.assertFalse(data["applied"])
        self.assertEqual(data["context_written_count"], 0)
        self.assertFalse(ctx_out.exists())

    def test_align_below_55_percent_rejected_even_with_confirmed(self) -> None:
        manifest_path, paragraphs_path, bookmarks_path = self._prepare_book_data(
            paragraph_count=40,
            matched_highlights=10,
            unmatched_highlights=10,
        )
        out_path = self.root / "alignment_low.json"
        ctx_out = self.root / "contexts_low.json"
        md_out = self.root / "context_low.md"

        for extra_args in ([], ["--confirmed"]):
            with self.subTest(extra_args=extra_args):
                res = run_script(
                    ALIGN_WEREAD,
                    [
                        "--manifest",
                        str(manifest_path),
                        "--paragraphs",
                        str(paragraphs_path),
                        "--bookmarks",
                        str(bookmarks_path),
                        "--out",
                        str(out_path),
                        "--context-out",
                        str(ctx_out),
                        *extra_args,
                    ],
                    cwd=self.root,
                )
                self.assertEqual(res.returncode, 1)
                data = json.loads(res.stdout)
                self.assertFalse(data["ok"])
                self.assertFalse(data["applied"])
                self.assertEqual(data["edition_status"], "rejected_low_match")
                self.assertFalse(data["requires_confirmation"])
                self.assertEqual(data["total_evidence"], 20)
                self.assertEqual(data["matched_count"], 10)
                self.assertEqual(data["context_written_count"], 0)
                self.assertEqual(data["uncovered_count"], 20)
                self.assertEqual(data["match_rate"], 0.5)
                self.assertFalse(ctx_out.exists())

        ctx_res = run_script(
            BUILD_CONTEXT,
            [
                "--paragraphs",
                str(paragraphs_path),
                "--alignment",
                str(out_path),
                "--out",
                str(md_out),
            ],
            cwd=self.root,
        )
        self.assertEqual(ctx_res.returncode, 1)
        self.assertFalse(md_out.exists())

    def test_align_no_fulltext_empty_paragraphs(self) -> None:
        manifest_path, paragraphs_path, bookmarks_path = self._prepare_book_data(
            paragraph_count=0,
            matched_highlights=0,
            unmatched_highlights=3,
        )
        out_path = self.root / "alignment_empty.json"
        res = run_script(
            ALIGN_WEREAD,
            [
                "--manifest",
                str(manifest_path),
                "--paragraphs",
                str(paragraphs_path),
                "--bookmarks",
                str(bookmarks_path),
                "--out",
                str(out_path),
            ],
            cwd=self.root,
        )
        self.assertEqual(res.returncode, 1)
        data = json.loads(res.stdout)
        self.assertFalse(data["ok"])
        self.assertFalse(data["applied"])
        self.assertEqual(data["edition_status"], "no_fulltext")
        self.assertEqual(data["total_evidence"], 3)
        self.assertEqual(data["context_written_count"], 0)
        self.assertEqual(data["uncovered_count"], 3)


class DocsContractAlignmentTest(unittest.TestCase):
    def test_skill_and_references_align_with_batch3_contract(self) -> None:
        skill_text = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
        edition_text = (REPO_ROOT / "references" / "edition-alignment.md").read_text(encoding="utf-8")
        import_text = (REPO_ROOT / "references" / "platform-import-guides.md").read_text(encoding="utf-8")
        workflow_text = (REPO_ROOT / "references" / "reading-workflow.md").read_text(encoding="utf-8")

        for tool_name in (
            "list_books",
            "remove_book",
            "restore_book",
            "import_reading_notes",
            "resolve_book_sources",
            "prepare_book_context",
            "align_book_fulltext",
            "patch_book_context",
            "save_book_synthesis",
            "query_cross_book_links",
            "prepare_roundtable_evidence",
            "generate_annual_checkup",
            "export_reading_artifacts",
            "build_reading_gallery",
        ):
            self.assertIn(tool_name, skill_text, f"SKILL.md 缺少 MCP 工具：{tool_name}")

        for cli_token in ("remove", "restore", "align", "patch-context", "export", "--skip-uncertain", "--confirmed"):
            self.assertIn(cli_token, skill_text, f"SKILL.md 缺少 CLI 入口或参数：{cli_token}")

        for env_token in (
            "COMMONPLACE_LLM_API_KEY",
            "COMMONPLACE_WEREAD_API_KEY",
            "COMMONPLACE_NOTION_TOKEN",
            "COMMONPLACE_FLOMO_WEBHOOK_URL",
        ):
            self.assertIn(env_token, skill_text, f"SKILL.md 缺少环境变量优先级说明：{env_token}")

        for token in (
            "55%",
            "85%",
            "confirmed",
            "needs_confirmation",
            "rejected_low_match",
            "total_evidence",
            "matched_count",
            "context_written_count",
            "uncovered_count",
        ):
            self.assertIn(token, edition_text, f"edition-alignment.md 缺少契约说明：{token}")

        for token in ("commonplace remove", "commonplace restore", "remove_book", "restore_book"):
            self.assertIn(token, import_text, f"platform-import-guides.md 缺少入口说明：{token}")

        for token in ("--skip-uncertain", "--resend-uncertain", "--force-resend-uncertain", "280"):
            self.assertIn(token, workflow_text, f"reading-workflow.md 缺少导出续传或延展研究说明：{token}")
