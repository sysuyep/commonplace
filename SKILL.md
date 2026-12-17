---
name: reading-synthesis
description: >-
  深度阅读、多平台划线同步、成人对等深谈、跨书主题阅读、思辨书单与个人阅读馆工作流。
  支持微信读书（接口增量同步或复制文本）、Kindle、得到图书、Apple Books、Readwise 等平台导入，
  以全文优先策略恢复完整上下文并按跨章节主线沉淀通用单书笔记，按主题标签聚合多书思想脉络，
  支持导出至 Obsidian、Notion、flomo、印象笔记、Word 与离线阅读馆 HTML。
  当用户说“整理这本书”“深读/剖析某本书”“同步读书笔记”“聊聊书里的某个问题”“做主题阅读”
  “多书对照/圆桌”“生成思辨书单”“查看或更新阅读馆”“移出不需要的书”或提供电子书与划线文件时使用。
  仅查询书目简介或零散百科问答无需启动本流程。
---

# Reading Synthesis 2.0

将散落在多平台的阅读划线与想法，转化为结合原书上下文的对等深谈、结构化单书主文档、跨书主题阅读与个人阅读馆。

## 核心原则

1. **意图驱动，按需直达**：直接响应用户当次自然语言诉求（查书、同步、整书剖析、单点问答、主题阅读、移出书目或导出阅读馆），不强行套用固定步骤表，也不呈现人为模式菜单。
2. **整书剖析坚持全文优先**：做全书深度整理时，先拉齐全部划线与个人想法，立即依据可靠 ISBN 与书目元数据生成用户已配置的检索入口并确认全文来源，基于完整上下文再提炼议题；仅在用户明确选择暂不提供全文时降级为受限基础稿，并如实标注语境边界。
3. **思考层与沉淀层分离**：原始划线库、电子书缓存、索引、多轮深谈与暂存问题留在 `~/.reading-synthesis/`；外部笔记工具中仅保留清晰的两层文档——单书主文档（`阅读/<书名>.md`）与跨书主题阅读文档（`阅读/主题阅读/<主题名>.md`）。
4. **成人对等深谈**：恢复语境并提出初步理解与候选议题后，直接向用户核对并按其意愿调整方向；不设字数、问数或轮次硬上限，通过强反方立论、具体语境检验与跨书对撞推进思考，依据对话信号自然收束。
5. **原文与论述严格分离**：引用块只放逐字原文并置于论述之前；解释、上下文恢复与用户判断融入连续书面语，禁止会议记录式标签；更新已有文档时只替换受管标记区，永不覆盖 `## 我的补充`。

## 首次使用检查

执行任务前静默检查 `~/.reading-synthesis/config.json`。若文件缺失，或阅读来源、书源与笔记目标均未配置，先读取 [references/onboarding.md](references/onboarding.md) 一次完成引导配置；已配置时静默跳过，仅在用户要求修改设置时再次进入。

## 按意图分发

| 用户意图 | 执行动作 | 按需读取参考文档 |
|---|---|---|
| 首次使用 / 修改平台、书源或笔记目录 | 检查并更新 `~/.reading-synthesis/config.json` 与 `providers.json` | [references/onboarding.md](references/onboarding.md) |
| 浏览、搜索或同步微信读书 / 多平台划线 | 微信读书走 `$weread-skills` 或粘贴文本；其他平台调 `import_reading_notes` 或 CLI；同步时自动清洗书名并联网补全缺失的两行客观书目简介 | [references/platform-import-guides.md](references/platform-import-guides.md) |
| 深入剖析整本书（全流程） | 全量拉取划线 → 生成检索入口并确认全文 → 建索引对齐 → 对等深谈 → 写单书笔记与导出 | 依次按需读 [file-intake.md](references/file-intake.md)、[discussion-protocol.md](references/discussion-protocol.md)、[reading-workflow.md](references/reading-workflow.md) |
| 只讨论某本书的 1–2 个具体问题 | 定位该书已有上下文（有本地索引时用 `search_book.py` 查相关段落），直接开聊 | [references/discussion-protocol.md](references/discussion-protocol.md) |
| 导入本地/云盘电子书、排查版本或质量问题 | 执行 `book_ingest.py` 与 `align_weread.py`，按阈值决定直接采用或请用户确认 | [file-intake.md](references/file-intake.md)、[edition-alignment.md](references/edition-alignment.md)、[quality-checks.md](references/quality-checks.md) |
| 跨书主题阅读 / 多书圆桌 / 思辨书单 / 阶段复盘 | 按 YAML `主题` 标签或选定书目聚合证据，梳理思想脉络、多书核心主张、核心分歧与思辨书单 | [references/thematic-reading.md](references/thematic-reading.md) |
| 移出书架 / 隐藏书目 / 恢复已隐藏书目 | 写入或移出 `ignored_books`（书库模式同步删库，Vault 模式保留原 `.md` 文件） | [references/platform-import-guides.md](references/platform-import-guides.md) |
| 查看或更新个人阅读馆 / 多端导出 | 调用 `build_reading_gallery`、`export_reading_artifacts`、CLI 或 DSH `reading_gallery` | 写作格式详见 [references/reading-workflow.md](references/reading-workflow.md) |

## 整书剖析的全文优先顺序

开展整本书深度剖析时，严格遵循以下顺序，避免在缺少上下文时草率总结：

1. **全量采集划线与想法**：拉取目标书目的全部个人划线与批注（微信读书须同时获取 `/book/bookmarklist` 与完整分页后的 `/review/list/mine`），严禁静默截断。
2. **生成检索入口并一次性确认全文**：优先使用平台明确返回的 ISBN 与元数据，调用 `resolve_book_sources` 或 `scripts/build_book_links.py --book-json` 展示用户配置的网站入口，并检索本地电子书库；若尚未取得全文，按 [references/file-intake.md](references/file-intake.md) 的 A/B/C/D 格式一次性确认全文来源。
3. **对齐并恢复全量上下文**：取得电子书后运行 `book_ingest.py`、`align_weread.py` 与 `build_context.py`，为全部划线提取前后段落并生成低体积上下文包，随后据此归纳初步理解与候选议题。
4. **仅在用户明示时降级**：只有用户明确选择 D（暂不提供全文）时，才按目录、全部划线与个人想法继续，并在开场和笔记页头诚实写明语境边界。

## 核心工具与运行入口

本地数据库、命令行、MCP 服务、独立脚本与阅读馆共享 `~/.reading-synthesis/`（含 `config.json`、`providers.json`、`library.db`、`cache/`、`exports/`）。

- **MCP 服务（`reading-synthesis mcp`）**：
  - 书库与输入：`list_books`、`import_reading_notes`、`resolve_book_sources`、`prepare_book_context`
  - 沉淀与跨书：`save_book_synthesis`、`query_cross_book_links`、`prepare_roundtable_evidence`、`generate_annual_checkup`
  - 导出与阅读馆：`export_reading_artifacts`（`obsidian` / `notion` / `flomo` / `evernote_enex` / `docx` / `html_report`）、`build_reading_gallery`
- **命令行（`reading-synthesis`）**：`serve`、`gallery`、`import`、`resolve`、`roundtable`、`checkup`、`export`、`mcp`（演示模式加 `--demo`）。
- **DeepSeek Harness 插件（`reading_gallery`）**：支持 `get_gallery`、`set_folder`、`build_standalone_html`、`remove_book` 与 `restore_book` 动作；监听配置、数据库与笔记目录变化并自动刷新缓存。
- **零依赖独立脚本（`${SKILL_DIR}/scripts/`）**：`book_ingest.py`、`align_weread.py`、`sync_evidence.py`、`build_context.py`、`search_book.py`、`build_book_links.py`。调用时以本 `SKILL.md` 所在目录作为 `SKILL_DIR`，使用绝对路径执行。
- **微信读书凭证**：配合 `$weread-skills` 调用接口时，优先读取环境变量 `WEREAD_API_KEY`，缺失时读取本地配置或系统钥匙串；严禁打印、写入日志或提交任何密钥。

## 参考文档索引（按需读取）

- [references/onboarding.md](references/onboarding.md)：首次运行初始化，或修改阅读平台、全文书源、笔记目标与客户端接入方式时读取。
- [references/platform-import-guides.md](references/platform-import-guides.md)：导入微信读书、Kindle、得到、Apple Books、Readwise 等平台笔记，以及移出或恢复书架书目时读取。
- [references/file-intake.md](references/file-intake.md)：生成 ISBN 检索入口、执行 A/B/C/D 全文确认、处理本地/Google Drive/OPDS/公版书源、多候选排序与安全边界时读取。
- [references/edition-alignment.md](references/edition-alignment.md)：评估电子书与划线版本的匹配率、处理旧版或不同译本并输出版本确认报告时读取。
- [references/quality-checks.md](references/quality-checks.md)：检查 EPUB、PDF、AZW3 质量等级、排查扫描版 OCR 或 DRM 阻断时读取。
- [references/discussion-protocol.md](references/discussion-protocol.md)：开展单书深谈或局部问答、运用三项深化动作、执行盘中轻量核查与自然收束时读取。
- [references/reading-workflow.md](references/reading-workflow.md)：编写第一层单书主文档、延展研究、增量更新受管标记区及适配跨笔记软件导出时读取。
- [references/thematic-reading.md](references/thematic-reading.md)：开展第二层 2 至 N 本书主题阅读、构建不限节点数的思想脉络、主持多书圆桌、编写思辨书单或阶段复盘时读取。
