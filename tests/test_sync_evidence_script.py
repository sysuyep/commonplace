"""Offline CLI regressions. All input and output live in a temporary directory."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sync_evidence.py"


def page(i, more=0, cursor=None):
    return {"reviews": [{"review": {"reviewId": str(i), "content": f"note-{i}",
                                    "chapterUid": 1, "range": "1-9"}}],
            "synckey": i + 1 if cursor is None else cursor, "hasMore": more}


class ScriptTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bookmarks = {"book": {"bookId": "river"}, "updated": [
            {"bookmarkId": "q", "chapterUid": 1, "range": "1-9", "markText": "quote"}]}
        self.sync({**page(99), "is_complete": True})
        self.before = self.saved()

    def saved(self):
        return [(self.root / name).read_bytes() for name in ("state", "index")]

    def sync(self, payload, *, error=False, changes="changes"):
        for name, data in (("marks", self.bookmarks), ("reviews", {"book_id": "river", **payload})):
            (self.root / name).write_text(json.dumps(data))
        result = subprocess.run([sys.executable, "-I", str(SCRIPT), "--bookmarks", "marks",
                                 "--reviews", "reviews", "--state", "state", "--changes", changes,
                                 "--markdown-out", "index"], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2 if error else 0, result.stderr)
        if not error:
            return json.loads(result.stdout)

    def partial(self, data, reason, cursor):
        before = self.saved()
        result = self.sync(data)
        self.assertEqual(self.saved(), before)
        self.assertFalse(result["is_complete"])
        self.assertFalse(result["applied"])
        self.assertEqual((result["book_id"], result["truncated_reason"], result["next_cursor"]),
                         ("river", reason, cursor))
        self.assertEqual(json.loads((self.root / "changes").read_text())["deleted"], [])

    def test_uncertified_aggregate(self):
        for extra in ({}, {"is_complete": False}, {"is_complete": True, "next_cursor": 4},
                      {"is_complete": True, "truncated_reason": "interrupted"},
                      {"is_complete": True, "totalCount": "3"}):
            with self.subTest(extra=extra):
                self.sync({**page(1), **extra})
                self.assertEqual(self.saved(), self.before)

    def test_resume(self):
        pages = {str(i): {**page(i, int(i < 40)), "totalCount": 41} for i in range(41)}
        self.partial({"pages": pages}, "max_pages", 40)
        self.sync({"pages": pages, "next_cursor": 39}, error=True)
        result = self.sync({"pages": {"40": pages["40"]}, "next_cursor": 40})
        self.assertTrue(result["is_complete"])
        self.assertIsNone(result["next_cursor"])
        self.assertEqual(set(json.loads(self.saved()[0])["evidence"]),
                         {"highlight:q"} | {f"thought:{i}" for i in range(41)})
        self.assertEqual(json.loads((self.root / "changes").read_text())["deleted"], ["thought:99"])
        self.sync({"pages": pages, "next_cursor": 40}, error=True)

    def test_bad_pages(self):
        for reason, last in [("cursor_stalled", page(2, 1, 2)), ("cursor_repeated", page(2, 1, 1)),
                             ("count_mismatch", {**page(2), "totalCount": "4"}),
                             ("invalid_page", {}), ("invalid_review", {"reviews": [{}], "hasMore": 0}),
                             ("invalid_cursor", page(2, 1, -1)), ("empty_page", {"reviews": [], "hasMore": 1}),
                             ("interrupted", None)]:
            with self.subTest(reason=reason):
                pages = {"0": page(0, 1), "1": page(1, 1)}
                if last is not None:
                    pages["2"] = last
                self.partial({"pages": pages}, reason, 2)
                last_page = page(2)
                if reason == "count_mismatch":
                    last_page["reviews"].extend(page(3)["reviews"])
                result = self.sync({"pages": {"2": last_page}, "next_cursor": 2})
                self.assertTrue(result["is_complete"])

    def test_report_cannot_replace_state(self):
        self.sync({"pages": {}}, changes="state", error=True)
        self.assertEqual(self.saved(), self.before)

    def test_damaged_checkpoint(self):
        self.partial({"pages": {"0": page(0, 1)}}, "interrupted", 1)
        path = self.root / "state.resume.json"
        saved = json.loads(path.read_text())
        saved["reviews"] = []
        path.write_text(json.dumps(saved))
        self.sync({"pages": {"1": page(1)}, "next_cursor": 1}, error=True)
        self.assertEqual(self.saved(), self.before)

    def test_same_position(self):
        self.sync({"is_complete": True, "hasMore": 0, "reviews": page(1)["reviews"] + page(2)["reviews"]})
        state, index = self.saved()
        for i in (1, 2):
            self.assertEqual(json.loads(state)["evidence"][f"thought:{i}"]["linked_bookmark_id"], "q")
            self.assertEqual(index.decode().count(f"note-{i}"), 1)

    def test_incomplete_marks_and_wrong_book(self):
        self.sync({"book_id": "other", "pages": {"0": page(1)}}, error=True)
        self.bookmarks["hasMore"] = 1
        self.partial({"pages": {"0": page(1)}}, "incomplete_bookmarks", None)
