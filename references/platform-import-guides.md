# 多平台阅读笔记导入与书架管理指引

本工具将主流阅读平台的划线与想法统一整理写入本地书库（`~/.commonplace/library.db`），按稳定标识执行增量同步，完整保留全部个人记录。

## 一、微信读书

### 方式 A：复制粘贴导出文本（免配置，通用默认）

1. 在微信读书手机 App 或网页端打开目标书籍，进入「笔记」页导出并复制笔记文本。
2. 直接粘贴进对话，或通过 `import_reading_notes(raw_text=..., platform="weread_text")`、命令行 `commonplace import <file>` 导入。
3. 系统自动识别书名、作者、章节、划线与个人想法。

### 方式 B：接口增量同步（可选，需已配置同步工具与密钥）

若用户环境已安装微信读书接口同步工具并配置了微信读书接口密钥（环境变量优先级为 `COMMONPLACE_WEREAD_API_KEY` > `WEREAD_API_KEY`，非空环境变量优先于 `~/.commonplace/config.json` 持久值，仅运行时生效且不写回磁盘）：

1. 先按书名检索确认 `bookId`，再拉取 `/book/info` 获取 ISBN、书名、作者、译者、出版社与出版时间。
2. 拉取完整书内材料：`/book/chapterinfo`（目录）、`/book/getprogress`（阅读进度）、`/book/bookmarklist`（全部个人划线）以及完整分页后的 `/review/list/mine`（全部个人想法），严禁静默截断。
3. 使用独立脚本做增量比对时运行：
   ```bash
   python3 "${SKILL_DIR}/scripts/sync_evidence.py" \
     --bookmarks /path/weread_bookmarklist.json \
     --reviews /path/weread_reviews_complete.json \
     --state /path/state.json \
     --changes /path/changes.json \
     --markdown-out /path/evidence.md
   ```
   `--reviews` 接收带有完整性标记的汇总结果，或按请求游标保存的分页数据，例如 `{"book_id":"river","pages":{"0":{"reviews":[],"hasMore":0}}}`。脚本每次最多处理 40 页。若分页中断，请保留状态文件旁的 `.resume.json` 续传文件，在下一批分页数据中提供相同的 `book_id` 和返回的 `next_cursor`，从该游标继续。没有有效续传文件时，从首页重新获取。

   只有 `is_complete=true`、`hasMore=0`、截断原因为空、没有后续游标且记录校验通过时，脚本才会按缺失项更新删除清单。若 `applied=false`，原状态和原文索引保持不变。请将 `--markdown-out` 指向独立的原文索引文件，避免覆盖手写笔记。
4. 必要时可补充读取 `/book/bestbookmarks` 作为参考，但不替代全文上下文准备。

## 二、Kindle

### 方式 A：Notebook HTML 或 CSV（推荐，保留完整章节名）

1. 在 Kindle App 或阅读器中打开目标书籍，进入「笔记本（Notebook）」导出 `.html` 或 `.csv`。
2. 调用 `import_reading_notes(file_path=..., platform="kindle_html")`（或 `kindle_csv`），或运行 `commonplace import <file>` 导入。

### 方式 B：批量导入 `My Clippings.txt`

1. 连接 Kindle 拷贝设备中的 `/documents/My Clippings.txt`（较新款采用 MTP 协议的机型，macOS 用户可使用 OpenMTP 等工具导出）。
2. 运行 `commonplace import /path/My\ Clippings.txt` 或调用 `import_reading_notes`，系统会自动按书拆分、合并重复划线并关联对应批注。

## 三、得到图书

- **方式 A（推荐）**：在得到 App 打开书籍笔记页，复制或分享单书笔记文本后，以 `platform="dedao"` 导入。
- **方式 B（网页批量导出）**：使用仓库 `scripts/dedao-browser-helper.user.js` 在本人已登录的 `dedao.cn` 书籍笔记页面展开全部笔记后导出 `.json` 文件再导入；该脚本不读取账号凭证，不向外发送数据。

## 四、Apple Books（苹果图书）

- **macOS 本地只读导入**：运行 `commonplace import --apple-books` 或调用 `import_reading_notes(apple_books=True)`，以严格只读模式读取本机数据库中的未删除划线与批注，不修改原文件。
- **跨平台文本导入**：将 Apple Books 笔记导出为纯文本或邮件正文后，以 `platform="apple_books"` 导入。

## 五、Readwise / Kobo / 多看阅读 / 通用摘录

- **Readwise**：导出标准 CSV 后以 `platform="readwise_csv"` 导入，自动按书拆分。
- **Kobo / 多看阅读**：导出单书 TXT 后以 `platform="auto"` 导入。
- **长文、PDF 摘录或纸质书抄录**：直接粘贴文本，用 `# 书名`、`## 章节` 与 `想法：` 标明结构，按 `universal` 模式导入。

## 六、元数据清洗与书架管理

### 1. 元数据清洗规则（适用所有导入书目）

- **去除书名尾部重复作者**：平台返回的书名末尾若附带重复作者名（如 `领导力沉思录 刘澜`），自动去除尾部作者词，同时保留书名本身包含作者名的作品（如《李录谈价值投资》《俞军产品方法论》）。
- **空作者保持留空**：平台或文档未署名作者时保持留空，严禁自动填充“佚名”或“未知”。
- **同名异书隔离与跨平台补录**：同名但作者不同或国际标准书号（ISBN）不同的书目会独立建档并返回冲突提示，不强行合并；同一本书跨平台补录时，系统保留原有完整章节目录与各条划线的来源平台信息。
- **补全书目简介**：同步或导入新书时，若平台未返回简介，或返回内容仅为分卷目录、营销榜单或错配文案，联网检索豆瓣读书或公开出版信息，提炼 **1–2 句、约 50–95 字、客观介绍全书核心主题的简介**写入书目 `intro`（通过 `save_book_synthesis(book_id=..., intro=...)` 省略 `threads` 可在补写简介时完整保留原有思考主线与跨书关联，也可使用 `update_book_fields` 或文档头部 `简介:` 字段）。严禁用个人划线摘录或阅读进度描述充当书架卡片简介。
- **书架默认排序**：阅读看板书架按阅读时间从最新到最早排列，无日期书目排在末尾。

### 2. 移出、隐藏与恢复书目

移出书架时，系统将书目写入 `ignored_books` 并执行可撤销隐藏，完整保留本地书库记录（含划线、语境、对话与思考主线）和外部笔记文件。隐藏期间，各导入入口统一跳过该书；恢复显示后原有内容完整恢复且可继续同步。

- **隐藏书目（可撤销）**：运行 `commonplace remove (--book-id ID | --external-id ID | --title TITLE)`，或调用 MCP 工具 `remove_book`。
- **恢复书目**：在书库设置中恢复，运行 `commonplace restore (--book-id ID | --external-id ID | --title TITLE | --all)`，或调用 MCP 工具 `restore_book`。
- **彻底删除（不可撤销）**：只有用户明确要求彻底删除并再次确认后，才可清除本地书库中的该书及关联记录；磁盘上的外部笔记文件仍会保留。

### 3. 全文对齐与局部补录入口速查

- **全文对齐**：运行 `commonplace align <book_id> --ebook <path> [--before 2] [--after 3] [--max-attach N] [--confirmed]`，或调用 MCP 工具 `align_book_fulltext`（参数：`book_id`、`ebook_path`、`before`、`after`、`max_attach`、`confirmed`），遵循 55% / 85% 分级与未确认不写入规则（详见 [edition-alignment.md](edition-alignment.md)）。
- **局部或纸书语境补录**：运行 `commonplace patch-context <book_id> (--text TEXT | --file PATH) [--evidence-id ID] [--source-label LABEL] [--level L2_snippet|L4_photo_voice]`，或调用 MCP 工具 `patch_book_context`（参数：`book_id`、`evidence_id`、`snippet_text`、`source_label`、`context_level`、`quote_text`、`thought_text`、`chapter_title`、`page_location`）。局部补录仅提升目标条目的语境依据，不影响同书其他条目。
