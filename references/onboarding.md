# 首次使用引导与环境配置

## 触发与跳过规则

- **何时触发**：仅当 `~/.reading-synthesis/config.json` 不存在，或文件中阅读平台、全文书源与笔记导出目标均未完成配置时，启动本引导。
- **何时跳过**：一旦基础配置已落盘，后续所有会话均静默跳过本引导，直接按用户意图执行；仅在用户明确提出“重新配置”“更换笔记目录”“新增书源网站”时再次读取。
- **沟通方式**：一次性列出以下四类配置项并标明默认值，允许用户只填写当下会用到的部分，其余留空后续随时补充，避免连续多轮盘问。

## 配置目录与隔离原则

全部私有配置、数据库与缓存固定存放在 `~/.reading-synthesis/`，与代码仓库和外部笔记目录物理隔离：

```text
~/.reading-synthesis/
├── config.json        # 平台密钥、笔记导出路径、偏好与 ignored_books（权限 0600）
├── providers.json     # 自定义图书检索直链模板、本地电子书库目录与 OPDS 目录
├── library.db         # 本地 SQLite 书库（原始划线、深谈记录、跨书关联）
├── cache/             # 电子书文本索引与出版封面缓存
└── exports/           # 默认导出文件目录
```

严禁将密钥、个人划线或私有书源配置提交至 Git 仓库，也严禁在对话或日志中打印明文密钥。

## 一、阅读平台与导入方式

请用户确认日常使用的阅读平台及偏好同步方式（可多选）：

1. **微信读书**：
   - **接口增量同步**：配置 `WEREAD_API_KEY`（支持环境变量、`config.json` 中 `weread.api_key` 或本机钥匙串），配合 `$weread-skills` 自动拉取书目、ISBN、目录、进度、全部划线与完整分页后的个人想法。
   - **零密钥粘贴文本**：直接从微信读书 App 或网页端导出笔记文本粘贴导入，适合免配置快速启动。
2. **Kindle**：
   - 推荐从 Kindle App / 设备导出 Notebook HTML 或 CSV（保留完整章节名）；
   - 也支持整份导入 `/documents/My Clippings.txt`（自动按书拆分、去重并挂载批注）。
3. **得到图书**：支持粘贴 App 导出文本，或使用仓库 `extras/dedao-browser-helper.user.js` 在已登录网页导出标准 JSON。
4. **Apple Books（macOS）**：支持严格只读模式直连本机数据库（`reading-synthesis import --apple-books`），也支持跨平台共享文本粘贴。
5. **Readwise / Kobo / 多看 / 通用文本**：支持 Readwise CSV 及任意结构化摘录粘贴。

具体导出与导入操作详见 [platform-import-guides.md](platform-import-guides.md)。

## 二、全文书源配置（`~/.reading-synthesis/providers.json`）

为了在整书剖析时快速定位可检索全文，可按需配置以下三项（均保存在用户本机）：

1. **自定义 ISBN / 书名检索模板（`providers`）**：
   - 默认预置正规公共书目、图书馆与公版书库（豆瓣读书、Open Library、Google Books、WorldCat、维基文库、古登堡计划、Semantic Scholar）。
   - 用户可按自身常用网站新增自定义检索模板，支持 `{isbn}`、`{isbn10}`、`{isbn13}`、`{title}`、`{title_clean}`、`{author}`、`{publisher}` 占位符，以及缺少 ISBN 时启用的 `fallback_url_template`。
   - 模板仅负责 URL 编码拼接跳转链接，不自动下载受版权保护文件，不绕过 DRM 或访问控制。
   - 单条自定义站点模板格式如下：
     ```json
     {
       "id": "custom-catalog",
       "name": "自定义书目检索",
       "enabled": true,
       "url_template": "https://example.org/search?isbn={isbn13}",
       "fallback_url_template": "https://example.org/search?q={title_clean}"
     }
     ```
   - 修改配置后运行校验命令确认格式无误：
     ```bash
     python3 "${SKILL_DIR}/scripts/build_book_links.py" \
       --config ~/.reading-synthesis/providers.json --check-config
     ```
2. **本地电子书库目录（`local_library_dirs`）**：填写存放个人合法无加密 EPUB、PDF、AZW3 的目录绝对路径。系统以只读方式检索匹配，不移动或修改原文件。
3. **Google Drive 与私人 OPDS 书库（`opds_catalogs`）**：如有 Google Drive 电子书可在整书导入时直接提供链接；如自建 Calibre-Web、Kavita 或 Komga，可将其 OPDS 地址写入 `opds_catalogs`。

## 三、笔记沉淀目标与跨软件适配（`config.json` 的 `exporters`）

确认用户最终沉淀读书笔记的目标工具（单书文档以通用 Markdown 与 YAML `主题` 字段为核心，按目标工具在导出时做原生适配）：

- **Obsidian**：填写 `exporters.obsidian_vault`（Vault 根目录）与 `exporters.obsidian_folder`（默认 `阅读`）。写入时保留 `## 我的补充` 手写区，并可选生成原生 `.canvas` 跨书关系白板。
- **Notion**：填写 `exporters.notion_token`（或环境变量 `NOTION_API_KEY`）及 `exporters.notion_books_db_id`（可选 `notion_topics_db_id`）。导出时自动按章节拆分折叠块并分批写入，完整保留全部划线。
- **印象笔记 / Bear / Word / 本地 Markdown 文件夹**：指定导出输出目录，分别生成 `.enex`、标准无方言 Markdown 或 `.docx` 文档。
- **flomo**：填写 `exporters.flomo_webhook_url` 将精选核心判断推送为短卡；留空时自动落盘为本地 Markdown。

## 四、工具形态与个人阅读馆连接

根据用户当前使用的宿主环境说明连接方式：

1. **MCP 服务模式（推荐接入 Claude Code / Codex / Cursor / Antigravity）**：
   - 在客户端配置中注册 stdio 服务：`command` 为 `reading-synthesis`，`args` 为 `["mcp"]`。
   - 在 AI 客户端内直接对话讨论时，由当前会话模型负责理解、追问与撰写，无需在 `config.json` 中重复配置独立的 `llm.api_key`。
2. **命令行与离线阅读馆**：
   - 启动本地阅读馆服务：`reading-synthesis serve --vault "<笔记目录>"`（开箱体验可运行 `reading-synthesis --demo serve`）。
   - 生成单文件离线阅读馆 HTML：`reading-synthesis gallery --vault "<笔记目录>" --out ./reading-gallery.html`。
3. **DeepSeek Harness（DSH）插件**：
   - 通过 `reading_gallery` 宿主工具与插件侧栏面板直接查看书架、主题阅读与思辨书单，支持在界面切换笔记目录或移出/恢复书目。
   - 后端通过文件指纹自动感知 `config.json`、`library.db` 及笔记目录中 `.md` 文件的变化，写入新笔记后再次打开即可看到最新内容，无需手动刷新。
4. **极简独立脚本模式**：若当前环境未安装 Python 包，仍可直接调用 `${SKILL_DIR}/scripts/` 下的 6 个零依赖脚本完成电子书入库、版本对齐、增量同步、上下文构建、全文检索与链接生成。

## 配置完成验收

配置项确认后，将用户提供的有效字段写入 `~/.reading-synthesis/config.json` 与 `~/.reading-synthesis/providers.json`，向用户简明回报已启用的平台、书源与笔记目标，随即转入用户当前的阅读任务。
