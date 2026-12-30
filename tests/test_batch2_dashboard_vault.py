"""第二批回归测试：主题笔记看板回读（vault_reader）与独立目录契约验证。"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from commonplace.gallery import build_gallery_from_vault, render_gallery_html


def _write_sample_books(vault: Path) -> None:
    (vault / "工坊制度史.md").write_text(
        """---
书名: 工坊制度史
作者: 作者甲
状态: 已读完
完成日期: 2025-11-10
主题:
  - 组织管理
---

# 工坊制度史

## 全书回顾

本书考察传统工坊如何通过师徒共处传递默会技能。
""",
        encoding="utf-8",
    )
    (vault / "流水线组织论.md").write_text(
        """---
书名: 流水线组织论
作者: 作者乙
状态: 已读完
完成日期: 2026-01-15
主题:
  - 组织管理
---

# 流水线组织论

## 全书回顾

本书分析现代工厂如何将工序拆解并沉淀为可复制的标准作业手册。
""",
        encoding="utf-8",
    )
    (vault / "项目协作考.md").write_text(
        """---
书名: 项目协作考
作者: 作者丙
状态: 已读完
完成日期: 2026-02-20
主题:
  - 组织管理
---

# 项目协作考

## 全书回顾

本书追踪跨学科项目制团队如何在弹性与规程之间建立平衡。
""",
        encoding="utf-8",
    )


def test_vault_reader_reads_standard_topic_note_without_comment_leakage(tmp_path: Path) -> None:
    vault = tmp_path / "notes"
    topic_dir = vault / "主题阅读"
    topic_dir.mkdir(parents=True)
    _write_sample_books(vault)

    digest = hashlib.sha256(b"sample-topic-body").hexdigest()
    (topic_dir / "组织知识传承的两种路径.md").write_text(
        f"""---
type: 主题阅读
category: 组织与管理
title: 组织知识传承的两种路径
tab_title: 知识传承路径
主题:
  - 组织管理
books:
  - 工坊制度史
  - 流水线组织论
---

<!-- commonplace-topic:start -->
<!-- generated:{digest} -->

# 组织知识传承的两种路径

围绕工坊师徒制与流水线手册化两种组织知识传承路径展开对照。

## 思想脉络

### 1. 1988｜基础视角｜《工坊制度史》
- 作者：作者甲
- 关系：理论源头
工坊制依靠师徒共处传递默会技能。

### 2. 2005｜并行路线｜《流水线组织论》
- 作者：作者乙
- 关系：并行路线
- 上游：《工坊制度史》
流水线通过分解工序将知识写入标准作业手册。

## 核心主张

### 《工坊制度史》：默会知识依赖长期共处

师徒制在非标环境中具有高适应性，但复制周期较长。[1]

### 《流水线组织论》：显性化流程提升复制效率

标准作业手册降低对个体熟练度的依赖，但容易压制现场改进。[2]

## 核心分歧

### 《工坊制度史》与《流水线组织论》的观点冲突

两种路径对一线人员自主判断权的信任前提截然相反。

## 综合判断

当工艺尚未定型时宜保留师徒协同，当流程成熟稳定后应推进显性化沉淀。

## 原文引证

- [1] 《工坊制度史》· 第 1 章：引言：“真正决定成败的手感，往往写在师傅的眼神里而不是规章里。”
- [2] 《流水线组织论》· 第三章：“只有拆成可检验的步骤，大规模协作才能稳定运行。”

## 来源书目

- [[../工坊制度史|《工坊制度史》]]
- [[../流水线组织论|《流水线组织论》]]

<!-- commonplace-topic:end -->

## 我的补充
""",
        encoding="utf-8",
    )

    payload = build_gallery_from_vault(vault, cache_dir=tmp_path / "cache", fetch_online=False)
    assert len(payload["books"]) == 3
    assert len(payload["comparisons"]) == 1

    comp = payload["comparisons"][0]
    assert comp["headline"] == "组织知识传承的两种路径"
    assert comp["tab_title"] == "知识传承路径"
    assert comp["category"] == "组织与管理"
    assert comp["lead"] == "围绕工坊师徒制与流水线手册化两种组织知识传承路径展开对照。"
    assert "<!--" not in comp["lead"]
    assert "generated:" not in comp["lead"]
    assert len(comp["book_ids"]) == 2

    # 思想脉络节点完整读回，且绑定至已读书目
    assert len(comp["lineage"]) == 2
    assert comp["lineage"][0]["era"] == "1988"
    assert comp["lineage"][0]["author"] == "作者甲"
    assert comp["lineage"][0]["relation"] == "理论源头"
    assert comp["lineage"][0]["kind"] == "read"
    assert comp["lineage"][0]["book_id"] == comp["book_a_id"]
    assert comp["lineage"][1]["parent"] == "《工坊制度史》"
    assert comp["lineage"][1]["relation"] == "并行路线"
    assert comp["lineage"][1]["book_id"] == comp["book_b_id"]

    # 核心主张与行内引证编号
    assert len(comp["core_claims"]) == 2
    assert comp["core_claims"][0]["cite_ids"] == [1]
    assert comp["core_claims"][1]["cite_ids"] == [2]

    # 核心分歧与综合判断
    assert len(comp["clashes"]) == 1
    assert "观点冲突" in comp["clashes"][0]["title"]
    assert "信任前提截然相反" in comp["clashes"][0]["body"]
    assert "推进显性化沉淀" in comp["synthesis"]

    # 原文引证（含带冒号章节名）且零注释残留
    assert len(comp["citations"]) == 2
    assert comp["citations"][0]["book"] == "《工坊制度史》"
    assert comp["citations"][0]["chapter"] == "第 1 章：引言"
    assert "师傅的眼神里" in comp["citations"][0]["text"]
    assert comp["citations"][1]["book"] == "《流水线组织论》"
    assert comp["citations"][1]["chapter"] == "第三章"
    assert all("<!--" not in c["text"] for c in comp["citations"])
    assert comp["supplements"] == []
    assert comp["user_notes"] == ""


def test_vault_reader_preserves_handwritten_supplements_and_no_marker_in_citations(tmp_path: Path) -> None:
    vault = tmp_path / "notes_reexport"
    topic_dir = vault / "主题阅读"
    topic_dir.mkdir(parents=True)
    _write_sample_books(vault)

    # 故意省略 ## 来源书目，验证紧跟在 ## 原文引证 后的 <!-- commonplace-topic:end --> 不会混入引证，
    # 且其后的 ## 我的补充 与无标题续写均被稳定读回。
    (topic_dir / "二次导出手写补充测试.md").write_text(
        """---
type: 主题阅读
category: 组织与管理
title: "二次导出：手写补充回读"
tab_title: 手写补充回读
主题:
  - 组织管理
books:
  - 工坊制度史
  - 流水线组织论
---

<!-- commonplace-topic:start -->
<!-- generated:deadbeef0123456789 -->

# 二次导出：手写补充回读

验证受管区二次更新后手写补充完整保留。

## 思想脉络

### 1. 1988｜基础视角｜《工坊制度史》
- 作者：作者甲
- 关系：理论源头
工坊制依靠师徒共处传递默会技能。

### 2. 2005｜修正转向｜《流水线组织论》
- 作者：作者乙
- 关系：修正转向
- 上游：《工坊制度史》
标准作业手册降低复制门槛。

## 核心主张

### 经验传承与流程沉淀

两种机制分别解决不确定性探索与规模化稳定交付问题。[1]

## 核心分歧

### 权责分配差异

一方将判断权留给现场工匠，另一方将判断权前移到工艺设计部门。

## 综合判断

结合团队所处发展阶段动态选择知识沉淀比例。

## 原文引证

- [1] 《工坊制度史》· 第二章：“手艺的边界往往在反复试错中才能被真正感知。”

<!-- commonplace-topic:end -->

这是紧跟在结束标记后的旧手写备注段落。

## 我的补充

我在实际管理中观察到，早期研发团队适合小规模师徒结对，进入交付期后再固化文档规范。

另外，评审清单本身也能成为连接默会经验与标准流程的桥梁。
""",
        encoding="utf-8",
    )

    payload = build_gallery_from_vault(vault, cache_dir=tmp_path / "cache", fetch_online=False)
    assert len(payload["comparisons"]) == 1
    comp = payload["comparisons"][0]

    assert comp["headline"] == "二次导出：手写补充回读"
    assert comp["lead"] == "验证受管区二次更新后手写补充完整保留。"
    assert len(comp["citations"]) == 1
    assert "反复试错" in comp["citations"][0]["text"]
    assert all("commonplace-topic" not in c["text"] for c in comp["citations"])

    assert len(comp["supplements"]) == 3
    assert "旧手写备注段落" in comp["supplements"][0]
    assert "早期研发团队适合小规模师徒结对" in comp["supplements"][1]
    assert "连接默会经验与标准流程的桥梁" in comp["supplements"][2]
    assert "<!--" not in comp["user_notes"]

    # 单文件离线 HTML 也能正确呈现补充章节
    html = render_gallery_html(payload)
    assert "我的补充" in html
    assert "早期研发团队适合小规模师徒结对" in html


def test_vault_reader_compat_with_legacy_sources_and_topic_subdir(tmp_path: Path) -> None:
    vault = tmp_path / "legacy_vault"
    legacy_topic_dir = vault / "主题对读"
    legacy_topic_dir.mkdir(parents=True)
    _write_sample_books(vault)

    (legacy_topic_dir / "旧版三书专题.md").write_text(
        """---
type: 跨书专题卡片
title: 三种组织协作方式对照
tab_title: 协作方式对照
sources:
  - 工坊制度史
  - 流水线组织论
  - 项目协作考
---

# 三种组织协作方式对照

把工坊、流水线与项目制三本书放在同一视角下观察协作边界。

## 两书立场

### 《工坊制度史》· 作者甲
依靠长期共处积累隐性经验。

工坊制度适合高定制、低批量任务。

### 《流水线组织论》· 作者乙
依靠拆解步骤降低协作波动。

流水线适合稳定需求下的大规模复制。

## 仍需保持的张力

- 标准化提升效率的同时，是否必然削弱一线人员的现场响应能力。

## 合起来看

三本书共同说明协作方式必须匹配任务的不确定性程度，而不是单一追求去层级或强管控。

## 原文依据

- 《项目协作考》· 第四章：“项目团队的韧性来自接口清晰与角色互补。”
""",
        encoding="utf-8",
    )

    payload = build_gallery_from_vault(vault, cache_dir=tmp_path / "cache", fetch_online=False)
    assert len(payload["comparisons"]) == 1
    comp = payload["comparisons"][0]

    assert comp["headline"] == "三种组织协作方式对照"
    assert len(comp["book_ids"]) == 3
    assert comp["lead"] == "把工坊、流水线与项目制三本书放在同一视角下观察协作边界。"
    assert len(comp["core_claims"]) == 2
    assert len(comp["clashes"]) == 1
    assert "标准化提升效率" in comp["clashes"][0]["body"]
    assert "匹配任务的不确定性程度" in comp["synthesis"]
    assert len(comp["citations"]) == 1
    assert comp["citations"][0]["book"] == "《项目协作考》"


def test_bridge_notes_dir_unification_and_legacy_diff_without_moving_files(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parent.parent
    bridge = repo_root / "dsh-plugin" / "bridge.py"
    home_dir = tmp_path / "isolated_home"

    notes_dir_a = tmp_path / "vault_a"
    nested_legacy = notes_dir_a / "阅读"
    nested_legacy.mkdir(parents=True)
    legacy_file = nested_legacy / "旧嵌套笔记.md"
    legacy_content = "---\n书名: 旧嵌套笔记\n---\n\n# 旧嵌套笔记\n\n## 全书回顾\n\n旧目录保留文件。\n"
    legacy_file.write_text(legacy_content, encoding="utf-8")

    # 1. 设定目录 A：写入 obsidian_notes_dir 且 obsidian_folder 置空，同时提示旧嵌套目录差异但不移动文件
    res_a = subprocess.run(
        [sys.executable, str(bridge), "--home", str(home_dir), "set-folder", "--vault", str(notes_dir_a)],
        capture_output=True,
        text=True,
        check=True,
    )
    out_a = json.loads(res_a.stdout)
    assert out_a["ok"] is True
    data_a = out_a["data"]
    assert data_a["notes_dir"] == str(notes_dir_a.resolve())
    assert len(data_a["legacy_dirs"]) == 1
    assert data_a["legacy_dirs"][0]["kind"] == "legacy_nested_dir"
    assert data_a["legacy_dirs"][0]["path"] == str(nested_legacy.resolve())
    assert data_a["legacy_dirs"][0]["note_count"] == 1
    assert "旧嵌套笔记.md" in data_a["legacy_dirs"][0]["note_files"]
    assert len(data_a["directory_warnings"]) == 1
    assert legacy_file.is_file() and legacy_file.read_text(encoding="utf-8") == legacy_content
    assert not (notes_dir_a / "旧嵌套笔记.md").exists()

    cfg = json.loads((home_dir / "config.json").read_text(encoding="utf-8"))
    assert cfg["exporters"]["obsidian_notes_dir"] == str(notes_dir_a.resolve())
    assert cfg["exporters"]["obsidian_vault"] == str(notes_dir_a.resolve())
    assert cfg["exporters"]["obsidian_folder"] == ""

    # 2. 在目录 A 放一册笔记后切换至目录 B，验证返回 previous_notes_dir 差异且原文件未移动
    a_book = notes_dir_a / "原目录笔记.md"
    a_book.write_text("---\n书名: 原目录笔记\n---\n\n# 原目录笔记\n", encoding="utf-8")
    notes_dir_b = tmp_path / "vault_b"
    notes_dir_b.mkdir(parents=True)

    res_b = subprocess.run(
        [sys.executable, str(bridge), "--home", str(home_dir), "set-folder", "--vault", str(notes_dir_b)],
        capture_output=True,
        text=True,
        check=True,
    )
    out_b = json.loads(res_b.stdout)
    assert out_b["ok"] is True
    data_b = out_b["data"]
    assert data_b["notes_dir"] == str(notes_dir_b.resolve())
    prev_entries = [d for d in data_b["legacy_dirs"] if d["kind"] == "previous_notes_dir"]
    assert len(prev_entries) == 1
    assert prev_entries[0]["path"] == str(notes_dir_a.resolve())
    assert "原目录笔记.md" in prev_entries[0]["note_files"]
    assert a_book.is_file()
    assert not (notes_dir_b / "原目录笔记.md").exists()

    # 3. 清空目录切回默认书库：恢复 obsidian_folder="阅读"
    res_clear = subprocess.run(
        [sys.executable, str(bridge), "--home", str(home_dir), "set-folder", "--vault", ""],
        capture_output=True,
        text=True,
        check=True,
    )
    out_clear = json.loads(res_clear.stdout)
    assert out_clear["ok"] is True
    assert out_clear["data"]["notes_dir"] == ""
    cfg_after = json.loads((home_dir / "config.json").read_text(encoding="utf-8"))
    assert cfg_after["exporters"]["obsidian_notes_dir"] == ""
    assert cfg_after["exporters"]["obsidian_vault"] == ""
    assert cfg_after["exporters"]["obsidian_folder"] == "阅读"


def test_bridge_delegates_to_shared_resolve_notes_dir_when_available(tmp_path: Path, monkeypatch) -> None:
    import importlib.util
    from dataclasses import dataclass
    from commonplace import config as app_config

    bridge_path = Path(__file__).resolve().parent.parent / "dsh-plugin" / "bridge.py"
    spec = importlib.util.spec_from_file_location("dsh_bridge_mod", bridge_path)
    assert spec and spec.loader
    bridge_mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "dsh_bridge_mod", bridge_mod)
    spec.loader.exec_module(bridge_mod)

    @dataclass(frozen=True)
    class FakeResolution:
        notes_dir: Path | None
        vault_root: Path | None
        relative_folder: str
        source: str
        is_configured: bool
        warnings: list[str]
        legacy_dirs: list[dict]

    called: list[dict] = []
    target_dir = tmp_path / "delegated_notes"
    target_dir.mkdir()

    def fake_resolve(cfg=None, **kwargs):
        called.append({"cfg": cfg, "kwargs": kwargs})
        return FakeResolution(
            notes_dir=target_dir,
            vault_root=target_dir,
            relative_folder="",
            source="explicit_notes_dir",
            is_configured=True,
            warnings=[],
            legacy_dirs=[],
        )

    monkeypatch.setattr(app_config, "resolve_notes_dir", fake_resolve, raising=False)
    res = bridge_mod._resolve_notes_dir({"exporters": {"obsidian_notes_dir": str(target_dir)}})
    assert len(called) == 1
    assert res.notes_dir == target_dir
    assert res.source == "explicit_notes_dir"

