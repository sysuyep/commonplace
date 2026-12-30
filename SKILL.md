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

将多平台电子书划线与个人想法放回原书上下文，通过对话厘清核心观点，再整理为结构清晰的单书笔记、跨书主题阅读与思辨书单，并在本地阅读看板（书斋）中查阅。

## 核心判断原则

1. **简短事实查询直接回答**：仅查询某书作者、出版年份、基本书目简介或零散事实问题时，直接给出答案，不强行启动整书整理或初始化流程；仅在用户需要同步划线、深入讨论、写入笔记、跨书分析或操作书架看板时按需加载对应参考文档。
2. **仅在选择影响结果时追问**：仅在版本不明（匹配率 55%–85% 或译本差异）、同名异书冲突、可能覆盖手写区、或用户要求彻底删除本地书库记录时停下来请用户确认。已有配置且来源未变化时不重复询问；允许用户在未提供全文时先按目录与全部划线形成基础稿，并如实标注资料范围与逐条覆盖率。
3. **把判断留给对话，把状态与恢复规则交给程序**：
   - 对话环节聚焦真实观点，保留**继续澄清**、**提出反例**、**跨书比较**与**结束对话并整理**四项自主选择，按讨论进展决定推进或自然结束，不按固定轮数强行推进。
   - 持久状态与恢复逻辑由程序统一管理：微信读书分页断点续传与完整性判定、全文对齐覆盖率统计与幂等去重、Notion 与 flomo 导出进度检查点与超时核对续传、无模型回退时年度复盘与思辨书单的通用候选依据标注。
4. **过程资料与正式笔记分离**：原始划线、电子书缓存、索引、过程讨论与暂存问题留在 `~/.commonplace/`；外部笔记目录仅保存单书笔记（`<笔记目录>/<书名>.md`）与跨书主题阅读（`<笔记目录>/主题阅读/<主题名>.md`）。书斋与 Obsidian 导出共用唯一最终笔记目录，不再拼接双层「阅读/阅读」；变更目录或存在旧嵌套目录时仅提示差异清单，不自动移动文件。
5. **原文与论述分离**：引用块只放逐字原文并置于论述之前，更新已有文档时只替换自动更新区，始终保留用户的 `## 我的补充`。单书笔记中的 `## 延展研究`（`research_markdown`）在网页书斋、桌面插件、离线看板及全部六种导出格式（Obsidian、Notion、Word、印象笔记、离线 HTML、flomo）中均有展示或导出；其中 flomo 受短卡片字数限制，超过 280 字时输出摘要并注明在 Obsidian 笔记或 Commonplace 书斋看板单书详情页查看完整版。

## 首次使用检查

执行整理或同步任务前静默检查 `~/.commonplace/config.json`。仅当文件缺失，或阅读平台、书源与笔记目录均未配置时，读取 [references/onboarding.md](references/onboarding.md) 一次补齐当前所需的必要配置；已有配置时直接跳过。

## 按意图分发

| 用户意图 | 执行动作 | 按需读取参考文档 |
|---|---|---|
| 简短书目或事实问答 | 直接作答，不启动整理流程 | 无需读取 |
| 首次使用 / 修改平台、书源或笔记目录 | 检查并更新 `~/.commonplace/config.json` 与 `providers.json` | [references/onboarding.md](references/onboarding.md) |
| 同步或导入多平台划线 | 按平台导入（同名异书独立建档提示，同书跨平台补录保留原有完整目录与各平台来源），同步自动清洗书名并补全客观简介 | [references/platform-import-guides.md](references/platform-import-guides.md) |
| 深入剖析整本书 | 收齐全部划线 → 确认全文与对齐上下文 → 深入对话 → 撰写单书笔记与导出 | 按需依次读 [file-intake.md](references/file-intake.md)、[discussion-protocol.md](references/discussion-protocol.md)、[reading-workflow.md](references/reading-workflow.md) |
| 只聊书里的 1–2 个具体问题 | 定位已有上下文（有本地索引时用 `search_book.py` 检索），直接展开讨论 | [references/discussion-protocol.md](references/discussion-protocol.md) |
| 导入电子书、版本对齐或文件质检 | 运行 `book_ingest.py` / `align_weread.py` 或 `commonplace align`，按 55% / 85% 门槛决定拒绝、请用户确认或写入 | [file-intake.md](references/file-intake.md)、[edition-alignment.md](references/edition-alignment.md)、[quality-checks.md](references/quality-checks.md) |
| 跨书主题阅读 / 多书圆桌 / 思辨书单 / 阶段复盘 | 按 YAML `主题` 标签或选定书目汇总证据，梳理思想脉络、核心主张、核心分歧与思辨书单 | [references/thematic-reading.md](references/thematic-reading.md) |
| 移出书架 / 隐藏或恢复书目 | 调用 `commonplace remove` / `restore` 或 MCP `remove_book` / `restore_book` 更新 `ignored_books`，保留原记录与笔记文件 | [references/platform-import-guides.md](references/platform-import-guides.md) |
| 查看阅读看板或导出至外部笔记软件 | 调用 `build_reading_gallery`、`export_reading_artifacts`、命令行或桌面端看板工具 | [references/reading-workflow.md](references/reading-workflow.md) |

## 整书整理后的跨书衔接

完成一本单书笔记保存后，静默检查书库或笔记目录中同一 `主题` 标签下是否已累计 **2 本及以上**书籍。满足条件且存在明显观点呼应或分歧时，在交付单书笔记时用一句话询问用户是否顺手新建或更新对应主题阅读或思辨书单；未经确认不擅自新建跨书文档。

## 工具与运行入口

本地书库、命令行、可选 MCP 服务、独立脚本与阅读看板共享 `~/.commonplace/`（含 `config.json`、`providers.json`、`library.db`、`cache/`、`exports/`）。

- **独立零依赖脚本（`${SKILL_DIR}/scripts/`）**：
  - `book_ingest.py`：提取 EPUB、PDF、无加密 AZW3 章节与段落并构建 SQLite 检索索引。
  - `align_weread.py`：按 55% / 85% 分级执行全量划线对齐（默认覆盖全部命中条目），支持 `--confirmed`、`--context-out`、`--before`、`--after`、`--max-attach`，重复执行自动去重。
  - `build_context.py`：按原书章节顺序构建紧凑上下文 Markdown。
  - `search_book.py`：按章节顺序检索本地 SQLite 索引并返回同章邻近段落。
  - `sync_evidence.py`：微信读书分页断点续传与增量比对。
  - `build_book_links.py`：依据书目元数据生成查书链接。
  - 调用时以本 `SKILL.md` 所在目录作为 `SKILL_DIR`，使用绝对路径执行。
- **命令行（`commonplace`）**：
  - 基础与分析：`serve`、`gallery`、`import`、`resolve`、`roundtable`、`checkup`、`mcp`（演示模式加 `--demo`）。
  - 隐藏与恢复：`remove (--book-id ID | --external-id ID | --title TITLE)`（可撤销隐藏，保留书库记录与笔记文件）；`restore (--book-id ID | --external-id ID | --title TITLE | --all)`。
  - 全文对齐与局部补录：`align <book_id> --ebook <path> [--before 2] [--after 3] [--max-attach N] [--confirmed]`；`patch-context <book_id> (--text TEXT | --file PATH) [--evidence-id ID] [--source-label LABEL] [--level L2_snippet|L4_photo_voice]`。
  - 导出与续传：`export <book_id> --target <target> [--out PATH] [--skip-uncertain] [--resend-uncertain] [--force-resend-uncertain]`。
- **可选 MCP 服务（`commonplace mcp`，共 14 项工具）**：
  - 书库与导入（5 项）：`list_books`、`remove_book`、`restore_book`、`import_reading_notes`、`resolve_book_sources`。
  - 语境准备与补录（3 项）：`prepare_book_context`（返回 `context_coverage` 及每条划线的覆盖状态与 `limited_evidence` 标注）、`align_book_fulltext`（参数：`book_id`、`ebook_path`、`before`、`after`、`max_attach`、`confirmed`）、`patch_book_context`（参数：`book_id`、`evidence_id`、`snippet_text`、`source_label`、`context_level`、`quote_text`、`thought_text`、`chapter_title`、`page_location`）。
  - 笔记与跨书（4 项）：`save_book_synthesis`（`threads` 可选：补写简介或延展研究时省略即可保留原有主线与跨书关联；误传空列表不清空，须显式传 `clear_threads: true`；删单条用 `remove_thread_ids`，修改时保留原 `id`）、`query_cross_book_links`、`prepare_roundtable_evidence`、`generate_annual_checkup`。
  - 导出与看板（2 项）：`export_reading_artifacts`（支持 `skip_uncertain`、`resend_uncertain`、`force_resend_uncertain` 续传控制）、`build_reading_gallery`。
- **可选桌面插件（DeepSeek Harness）**：启用 `reading_gallery` 宿主工具时，可直接读取书架、切换目录、隐藏或恢复书目、查看延展研究及生成离线 HTML。

## 环境变量优先级与凭证安全

进程中非空环境变量始终优先于 `~/.commonplace/config.json` 中同名非空持久值，仅在当前运行时生效，绝不写回磁盘配置文件。各项配置的环境变量优先级依次为：

- `llm.api_key`：`COMMONPLACE_LLM_API_KEY` > `READING_SYNTHESIS_LLM_API_KEY` > `OPENAI_API_KEY`
- `llm.base_url`：`COMMONPLACE_LLM_BASE_URL` > `READING_SYNTHESIS_LLM_BASE_URL` > `OPENAI_BASE_URL`
- `llm.model`：`COMMONPLACE_LLM_MODEL` > `READING_SYNTHESIS_LLM_MODEL` > `OPENAI_MODEL`
- `weread.api_key`：`COMMONPLACE_WEREAD_API_KEY` > `WEREAD_API_KEY`
- `exporters.notion_token`：`COMMONPLACE_NOTION_TOKEN` > `COMMONPLACE_NOTION_API_KEY` > `NOTION_API_KEY`
- `exporters.notion_books_db_id`：`COMMONPLACE_NOTION_BOOKS_DB_ID` > `NOTION_BOOKS_DB_ID`
- `exporters.flomo_webhook_url`：`COMMONPLACE_FLOMO_WEBHOOK_URL` > `FLOMO_WEBHOOK_URL`

严禁打印、写入日志或提交任何明文密钥。

## 参考文档索引（按需读取）

- [references/onboarding.md](references/onboarding.md)：首次初始化，或调整阅读平台、书源、环境变量与笔记目录时读取。
- [references/platform-import-guides.md](references/platform-import-guides.md)：导入各阅读平台笔记、清洗书目元数据，以及隐藏或恢复书架书目时读取。
- [references/file-intake.md](references/file-intake.md)：生成查书链接、执行全文确认、本地与公版书源检索及局部纸书补录时读取。
- [references/edition-alignment.md](references/edition-alignment.md)：评估电子书版本匹配率（55% / 85% 分级）、查看覆盖率指标与处理不同译本时读取。
- [references/quality-checks.md](references/quality-checks.md)：检查 EPUB、PDF、AZW3 文本质量、排查扫描版 OCR 或加密文件时读取。
- [references/discussion-protocol.md](references/discussion-protocol.md)：开展整书深谈或单点问答、运用三项深化动作与自主选择讨论节奏时读取。
- [references/reading-workflow.md](references/reading-workflow.md)：撰写单书笔记、延展研究、增量更新自动更新区及多格式导出续传时读取。
- [references/thematic-reading.md](references/thematic-reading.md)：开展 2 至 N 本书主题阅读、构建思想脉络、多书圆桌、思辨书单与阶段复盘时读取。
