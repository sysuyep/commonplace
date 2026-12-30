# 首次使用引导与基础配置

## 触发与跳过规则

- **何时触发**：仅当 `~/.commonplace/config.json` 不存在，或文件中阅读平台、书源与笔记保存目录均未配置时启动本引导。
- **何时跳过**：基础配置保存后，后续会话一律静默跳过本引导，直接处理用户当前请求；仅在用户明确要求修改配置、更换笔记目录或增删查书链接时再次进入。
- **沟通方式**：一次性列出以下三类核心设置并给出默认值，允许用户只填写当前会用到的部分，其余留空后续随时补充，避免连续多轮追问。

## 本地数据存放目录

所有私有配置、本地书库与缓存统一存放在 `~/.commonplace/`，与代码仓库和外部笔记目录分开保存：

```text
~/.commonplace/
├── config.json        # 平台设置、笔记导出目录、偏好与已隐藏书目
├── providers.json     # 自定义查书链接模板、本地电子书目录与私人书库地址
├── library.db         # 本地 SQLite 书库（原始划线、讨论记录、跨书关联）
├── cache/             # 电子书文本索引与书封缓存
└── exports/           # 默认导出目录
```

严禁将密钥、个人划线或私有配置提交至公开仓库，也严禁在对话或日志中打印明文密钥。

## 环境变量优先级规则

进程中设置的非空环境变量始终优先于 `~/.commonplace/config.json` 中同名的非空持久配置，仅在当前进程运行时生效，绝不写回磁盘文件。配置页面与设置接口通过 `env_overrides` 字段名列表提示当前被环境变量覆盖的项目，不暴露明文密钥。各项配置的优先级顺序如下：

- `llm.api_key`：`COMMONPLACE_LLM_API_KEY` > `READING_SYNTHESIS_LLM_API_KEY` > `OPENAI_API_KEY`
- `llm.base_url`：`COMMONPLACE_LLM_BASE_URL` > `READING_SYNTHESIS_LLM_BASE_URL` > `OPENAI_BASE_URL`
- `llm.model`：`COMMONPLACE_LLM_MODEL` > `READING_SYNTHESIS_LLM_MODEL` > `OPENAI_MODEL`
- `weread.api_key`：`COMMONPLACE_WEREAD_API_KEY` > `WEREAD_API_KEY`
- `exporters.notion_token`：`COMMONPLACE_NOTION_TOKEN` > `COMMONPLACE_NOTION_API_KEY` > `NOTION_API_KEY`
- `exporters.notion_books_db_id`：`COMMONPLACE_NOTION_BOOKS_DB_ID` > `NOTION_BOOKS_DB_ID`
- `exporters.flomo_webhook_url`：`COMMONPLACE_FLOMO_WEBHOOK_URL` > `FLOMO_WEBHOOK_URL`

## 一、常用阅读平台（可多选）

向用户确认平时使用的阅读平台及偏好导入方式：

1. **微信读书**：
   - **直接粘贴文本（免配置）**：在微信读书 App 或网页端导出笔记文本，直接粘贴进对话即可导入。
   - **可选接口增量同步**：若用户已安装支持微信读书接口的同步工具并持有 `WEREAD_API_KEY`（通过环境变量、本机配置或系统钥匙串读取），可自动增量同步书目、目录、进度、全部划线与个人想法。
2. **Kindle**：支持导入 Kindle 导出的 Notebook HTML / CSV（保留完整章节名），或直接导入设备中的 `My Clippings.txt`。
3. **得到图书**：支持粘贴 App 导出的单书笔记文本，或使用仓库 `scripts/dedao-browser-helper.user.js` 在本人已登录网页导出标准 JSON。
4. **Apple Books**：macOS 支持只读直连本机数据库导入（`commonplace import --apple-books`），其他系统支持导出文本粘贴。
5. **Readwise / Kobo / 多看 / 通用文本**：支持 Readwise CSV 及任意结构化摘录粘贴。

详细导入与元数据清洗规则见 [platform-import-guides.md](platform-import-guides.md)。

## 二、笔记最终保存位置

确认整理后的正式笔记保存到哪里（底层统一使用标准 Markdown 与 YAML `主题` 标签，导出时按目标工具自动适配）：

- **Obsidian / 本地 Markdown 文件夹**：填写唯一最终笔记目录的绝对路径（例如 Obsidian 库中的 `阅读` 文件夹）。书斋设定与 Obsidian 导出共用这一目录，不再额外拼接双层「阅读/阅读」；变更目录或检测到旧嵌套目录时，系统只提示差异清单，不自动移动用户文件。更新文档时只更新自动生成部分，保留文末 `## 我的补充` 手写区。
- **Notion**：可选填写 Notion Integration Token（或环境变量 `NOTION_API_KEY`）及目标书库 Database ID。
- **印象笔记 / Word / Bear**：指定本地导出目录，生成 `.enex`、`.docx` 或通用 Markdown 文件。
- **flomo**：可选填写 Webhook 地址推送精选卡片，留空时导出为本地文本文件。

## 三、可选：本地电子书目录与查书链接

如果用户希望在整书整理时自动恢复原书全文上下文，可按需配置以下两项（均只保存在本机 `~/.commonplace/providers.json`，没有可直接跳过）：

1. **本地电子书目录**：填写存放个人合法无加密 EPUB、PDF、AZW3 的本地目录绝对路径，程序仅只读检索，不移动或修改原文件。
2. **自定义查书链接与私人书库**：默认预置豆瓣读书、Open Library、Google Books、WorldCat、维基文库、古登堡计划、Semantic Scholar 等公开书目入口；用户也可新增自定义检索链接模板（支持 `{isbn}`、`{isbn10}`、`{isbn13}`、`{title}`、`{title_clean}`、`{author}`、`{publisher}` 占位符与 `fallback_url_template`）或自建 OPDS 书库地址。模板只负责拼接跳转链接，不自动下载受版权保护文件。修改后可用以下命令校验格式：
   ```bash
   python3 "${SKILL_DIR}/scripts/build_book_links.py" \
     --config ~/.commonplace/providers.json --check-config
   ```

## 四、可选：阅读看板与客户端工具说明

仅在用户询问怎么查看看板或需要批量操作本地书库时简要说明：

- **本地阅读看板（书斋）**：浏览器访问运行 `commonplace serve`，离线分享运行 `commonplace gallery`；若使用 DeepSeek Harness 桌面端，可在侧栏「书斋」面板直接打开，数据变化会自动更新。
- **可选 MCP 服务**：在支持 MCP 的客户端中配置 `commonplace mcp` 后，对话中可直接读写本地书库与导出笔记；在对话客户端内讨论时直接使用当前会话模型，无需单独填写模型 API 密钥。
- **零依赖独立脚本**：即使未安装 Python 包，也可直接调用 `${SKILL_DIR}/scripts/` 下的脚本完成电子书入库、划线对齐、上下文构建与全文检索。

## 配置完成验收

确认后将有效项写入 `~/.commonplace/config.json` 与 `~/.commonplace/providers.json`，简明反馈已启用的平台、笔记保存路径与可选书源，随即开始用户当前的阅读任务。
