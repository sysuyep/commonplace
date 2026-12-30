---
name: commonplace
description: >-
  个人深度阅读、多平台划线同步、理解式对话剖析、跨书主题阅读、思辨书单与本地阅读看板工作流。
  支持微信读书、Kindle、得到图书、Apple Books、Readwise 及通用文本导入，
  优先结合原书全文恢复划线上下文，通过充分对话理清核心观点并整理单书笔记、跨书主题阅读与思辨书单，
  支持导出至 Obsidian、Notion、flomo、印象笔记、Word 与单文件离线阅读看板。
  当用户说“整理这本书”“深读/聊聊某本书”“同步读书笔记”“做主题阅读”
  “多书对比/圆桌”“生成思辨书单”“查看或更新阅读看板”“移出不需要的书”或提供电子书与划线文件时使用。
  仅查询书目简介或零散百科问答无需启动本流程。
---

# Commonplace

将散落在多平台的电子书划线与想法，放回原书上下文，通过充分对话把核心观点想明白，再整理成结构清晰的单书笔记、跨书主题阅读与思辨书单，并在本地阅读看板（书斋）中回顾。

## 核心原则

1. **按需求直达**：直接回应用户当次诉求（同步划线、整书剖析、局部问答、主题阅读、思辨书单、书架整理或打开阅读看板），不强行套用固定流程表，也不展示人为模式菜单。
2. **整书剖析优先恢复全文语境**：做全书深度整理时，先拉齐全部划线与个人想法，依据可靠 ISBN 与书目信息检索本地电子书或生成查书链接并一次性确认全文来源；仅在用户明确选择暂不提供全文时采用无全文基础稿，并如实注明语境范围。
3. **过程资料与正式笔记分离**：原始划线、电子书缓存、索引、过程讨论与暂存问题留在 `~/.commonplace/`；外部笔记目录中只保留两层笔记——单书笔记（`<笔记目录>/<书名>.md`）与跨书主题阅读（`<笔记目录>/主题阅读/<主题名>.md`）。书斋设定与 Obsidian 导出共用唯一最终笔记目录，不再额外拼接双层「阅读/阅读」；变更目录或存在旧嵌套目录时，系统只提示差异清单，不自动移动用户文件。
4. **对等深入讨论**：先呈现基于上下文的初步理解与候选议题，向用户核对并按其意愿调整方向；不设字数、问数或轮次上限，通过反方质疑、具体场景检验与已有书库对照推进思考，依据对话进展自然收束。
5. **原文与论述分离**：引用块只放逐字原文并置于论述之前；解释、上下文恢复与用户判断融入连续书面语，不使用“书中在说 / 你的思考”类切段标签；更新已有文档时只替换自动更新区，始终保留用户的 `## 我的补充`。

## 首次使用检查

执行任务前静默检查 `~/.commonplace/config.json`。若文件缺失，或阅读平台、书源与笔记目录均未配置，先读取 [references/onboarding.md](references/onboarding.md) 一次完成基础设置；已有配置时直接跳过，仅在用户要求调整设置时再次进入。

## 按意图分发

| 用户意图 | 执行动作 | 按需读取参考文档 |
|---|---|---|
| 首次使用 / 修改平台、书源或笔记目录 | 检查并更新 `~/.commonplace/config.json` 与 `providers.json` | [references/onboarding.md](references/onboarding.md) |
| 同步或导入多平台划线 | 按平台导入笔记（微信读书支持粘贴文本，或通过已配置的同步工具增量拉取）；同名不同作者或不同国际标准书号会独立建档并返回冲突提示，同书跨平台补录保留原有完整章节目录与各平台来源；同步时自动清洗书名并联网补全客观简介 | [references/platform-import-guides.md](references/platform-import-guides.md) |
| 深入剖析整本书 | 收齐全部划线 → 确认全文与对齐上下文 → 深入对话 → 撰写单书笔记与导出 | 依次按需读 [file-intake.md](references/file-intake.md)、[discussion-protocol.md](references/discussion-protocol.md)、[reading-workflow.md](references/reading-workflow.md) |
| 只聊书里的 1–2 个具体问题 | 定位已有上下文（有本地索引时用 `search_book.py` 查相关段落），直接展开讨论 | [references/discussion-protocol.md](references/discussion-protocol.md) |
| 导入电子书、排查版本或文件质量 | 运行 `book_ingest.py` 与 `align_weread.py`，按匹配率决定直接采用或请用户确认 | [file-intake.md](references/file-intake.md)、[edition-alignment.md](references/edition-alignment.md)、[quality-checks.md](references/quality-checks.md) |
| 跨书主题阅读 / 多书圆桌 / 思辨书单 / 阶段复盘 | 按 YAML `主题` 标签或选定书目汇总证据，梳理思想脉络、核心主张、核心分歧与思辨书单 | [references/thematic-reading.md](references/thematic-reading.md) |
| 移出书架 / 隐藏或恢复书目 | 更新 `ignored_books`，保留书库记录和笔记文件，支持恢复显示 | [references/platform-import-guides.md](references/platform-import-guides.md) |
| 查看阅读看板或导出至外部笔记软件 | 调用 `build_reading_gallery`、`export_reading_artifacts`、命令行或桌面端看板工具 | 写作与导出格式详见 [references/reading-workflow.md](references/reading-workflow.md) |

## 整书整理后的跨书衔接

每当完成一本单书笔记的撰写与保存后，静默检查书库或笔记目录中同一 `主题` 标签下是否已累计 **2 本及以上**书籍。若已满足条件且书籍之间存在明显的观点呼应或分歧，在交付单书笔记时用一句话主动询问用户：是否顺手新建或更新对应的跨书主题阅读，或更新思辨书单。未经用户确认不擅自新建跨书文档。

## 工具与运行入口

本地书库、命令行、可选 MCP 服务、独立脚本与阅读看板共享 `~/.commonplace/`（含 `config.json`、`providers.json`、`library.db`、`cache/`、`exports/`）。

- **独立零依赖脚本（`${SKILL_DIR}/scripts/`）**：`book_ingest.py`、`align_weread.py`、`sync_evidence.py`、`build_context.py`、`search_book.py`、`build_book_links.py`。调用时以本 `SKILL.md` 所在目录作为 `SKILL_DIR`，使用绝对路径执行。
- **可选 MCP 服务（`commonplace mcp`）**：
  - 书库与导入：`list_books`、`import_reading_notes`、`resolve_book_sources`、`prepare_book_context`
  - 笔记与跨书：`save_book_synthesis`、`query_cross_book_links`、`prepare_roundtable_evidence`、`generate_annual_checkup`。其中 `save_book_synthesis` 的 `threads` 参数为可选：仅补写简介或延展研究时省略 `threads` 可完整保留原有思考主线与跨书关联；误传空列表不会清空（须显式传入 `clear_threads: true`）；精确删除单条主线使用 `remove_thread_ids`，修改主线时尽量保留原 `id` 以保持跨书关联稳定指向。
  - 导出与看板：`export_reading_artifacts`、`build_reading_gallery`
- **命令行（`commonplace`）**：`serve`、`gallery`、`import`、`resolve`、`roundtable`、`checkup`、`export`、`mcp`（演示模式加 `--demo`）。
- **可选桌面插件（DeepSeek Harness）**：若当前环境已启用 `reading_gallery` 宿主工具，可直接调用其读取书架、切换目录、移出/恢复书目或生成离线 HTML。
- **凭证安全**：读取平台接口密钥时优先使用环境变量或本机安全配置；严禁打印、写入日志或提交任何密钥。

## 参考文档索引（按需读取）

- [references/onboarding.md](references/onboarding.md)：首次初始化，或调整阅读平台、书源与笔记保存目录时读取。
- [references/platform-import-guides.md](references/platform-import-guides.md)：导入各阅读平台笔记、清洗书目元数据，以及移出或恢复书架书目时读取。
- [references/file-intake.md](references/file-intake.md)：生成查书链接、执行 A/B/C/D 全文确认、本地与公版书源检索及安全边界时读取。
- [references/edition-alignment.md](references/edition-alignment.md)：评估电子书与平台划线的版本匹配率、处理旧版或不同译本时读取。
- [references/quality-checks.md](references/quality-checks.md)：检查 EPUB、PDF、AZW3 文本质量、排查扫描版 OCR 或加密文件时读取。
- [references/discussion-protocol.md](references/discussion-protocol.md)：开展整书深谈或单点问答、运用三项深化动作、执行讨论中查证与自然收束时读取。
- [references/reading-workflow.md](references/reading-workflow.md)：撰写单书笔记、延展研究、增量更新自动更新区及多软件导出时读取。
- [references/thematic-reading.md](references/thematic-reading.md)：开展 2 至 N 本书主题阅读、构建思想脉络、多书圆桌、思辨书单与阶段复盘时读取。
