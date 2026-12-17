# 多平台阅读笔记导入与书架管理指引

Reading Synthesis 2.0 通过统一输入层将主流阅读平台的划线与想法标准化写入本地书库（`~/.reading-synthesis/library.db`），并按稳定标识执行增量同步，保留全部个人记录不做静默截断。

## 一、微信读书（双通道）

### 通道 A：官方接口增量同步（适合长期追踪与整书剖析）

1. 配合 `$weread-skills` 并配置 `WEREAD_API_KEY`（支持环境变量、`~/.reading-synthesis/config.json` 中 `weread.api_key` 或 macOS 钥匙串）。
2. 先经 `/store/search` 确认 `bookId`，再调用 `/book/info` 获取可靠 ISBN、书名、作者、译者、出版社与出版时间。
3. 拉取完整书内材料：`/book/chapterinfo`（目录）、`/book/getprogress`（阅读进度）、`/book/bookmarklist`（全部个人划线）以及**完整分页后**的 `/review/list/mine`（全部个人想法）。
4. 使用独立脚本增量比对时运行：
   ```bash
   python3 "${SKILL_DIR}/scripts/sync_evidence.py" \
     --bookmarks /path/weread_bookmarklist.json \
     --reviews /path/weread_reviews_complete.json \
     --state /path/state.json \
     --changes /path/changes.json \
     --markdown-out /path/evidence.md
   ```
5. 必要时可额外拉取 `/book/bestbookmarks` 作为补充参考，但绝不替代全文上下文准备。

### 通道 B：零密钥复制粘贴纯文本（免配置快速导入）

1. 在微信读书手机 App 或网页端（`weread.qq.com`）打开目标书籍，进入「笔记」页点击「导出 → 复制到剪贴板」。
2. 直接在对话中粘贴，或通过 MCP `import_reading_notes(raw_text=..., platform="weread_text")`、命令行 `reading-synthesis import <file>` 导入。
3. 系统自动识别书名、作者、章节、划线与个人想法。

## 二、Kindle

### 方式 A：Notebook HTML 或 CSV（推荐，保留完整章节名）

1. 在 Kindle 手机 App（iOS / Android）或 Kindle 阅读器中打开目标书籍，进入「笔记本（Notebook）」点击「导出（Export）」，保存为 `.html` 或 `.csv`。
2. 调用 `import_reading_notes(file_path=..., platform="kindle_html")`（或 `kindle_csv`），或运行 `reading-synthesis import <file>` 完成导入。

### 方式 B：批量导入 `My Clippings.txt`

1. 通过数据线连接 Kindle，复制设备中的 `/documents/My Clippings.txt`。
2. **macOS 与 2024–2026 新款 Kindle 说明**：第 12 代 Paperwhite、Colorsoft、Scribe 等机型采用媒体传输协议（MTP）替代传统 U 盘模式，macOS 用户可使用 OpenMTP 等工具拷出文件。
3. 执行 `reading-synthesis import /path/My\ Clippings.txt` 或通过 `import_reading_notes` 导入，系统自动按书名拆分多本书、合并同位置反复微调产生的重复高亮，并将同位置批注挂载到对应划线。

## 三、得到图书

### 方式 A：App 单书导出文本

在得到 App 打开目标书籍笔记页，复制或分享单书笔记文本后，以 `platform="dedao"` 导入。

### 方式 B：网页端轻量导出脚本

1. 仓库 `extras/dedao-browser-helper.user.js` 提供开源透明的页面整理脚本，不采集账号凭证、不向外发送数据。
2. 在本人已登录的 `dedao.cn` 书籍笔记页面展开完整列表后点击导出，生成本地 `.json` 文件并导入。

## 四、Apple Books（苹果图书）

### 方式 A：macOS 本机只读直连（零配置）

在 macOS 上运行 `reading-synthesis import --apple-books` 或调用 `import_reading_notes(apple_books=True)`，程序以严格只读模式（`mode=ro`）读取本地 `BKLibrary-*.sqlite` 与 `AEAnnotation_*.sqlite` 中的全部未删除划线与批注，绝不修改原数据库。

### 方式 B：跨平台文本导出

在 iOS 或 macOS 的 Apple Books 中将笔记导出为纯文本或邮件正文后，以 `platform="apple_books"` 导入。

## 五、Readwise / Kobo / 多看阅读 / 通用摘录

- **Readwise**：导出标准 CSV 文件后使用 `platform="readwise_csv"` 导入，自动按书拆分。
- **Kobo / 多看阅读**：导出单书 TXT 后通过 `platform="auto"` 导入。
- **深度长文、PDF 摘录或纸质书抄录**：直接粘贴文本并使用 `# 书名`、`## 章节` 与 `想法：` 标记结构，系统以 `universal` 模式解析入库。

## 六、元数据清洗与书架清理（移出、隐藏与恢复）

### 1. 通用元数据清洗规则（面向所有导入书目）

- **书名尾部重复作者去重**：当平台返回的书名末尾经空格、斜杠、间隔号或括号附带作者名（如 `领导力沉思录 刘澜`）时，自动去除重复作者词，同时保留书名本身固有的作者名（如《李录谈价值投资》《俞军产品方法论》）。
- **空作者保持留空**：遇到导入文档或平台未返回作者信息的书目，统一保留空值，绝不自动填充“佚名”或“未知”。
- **书目简介补全（面向首页书架卡片）**：通过本技能同步或导入新书时，若平台未返回 `intro`、或返回的出版简介仅为分卷目录、营销榜单或错配文案，智能体应基于联网检索（豆瓣读书/出版信息）提炼 **1–2 句、约 50–95 字、客观平实介绍全书核心主题的书目简介**，写入书目 `intro`（通过 `save_book_synthesis(intro=...)`、`update_book_fields` 或 Markdown frontmatter `简介:`）。严禁用个人划线“摘录：……”或“目前的划线 / 目前读到的内容”等阅读进度表述充当书架卡片简介。
- **书架默认排序**：个人阅读馆书架按阅读时间从最新到最早倒序排列（无日期书目排在末尾）。

### 2. 书架清理：移出、隐藏与恢复书目

当用户提出“移出这本书”“隐藏误同步的书”“删掉某本不想显示的书”或“恢复被隐藏的书”时，严格按当前数据源区分行为，绝不误删用户手写笔记文件：

- **本地书库模式（`library.db`）**：删除数据库中的该书及相关证据记录，同时将其 `external_book_id` 与规范化书名记录至 `~/.reading-synthesis/config.json` 的 `ignored_books` 列表，避免后续全量同步时重新导入。
- **Obsidian / Vault 目录模式**：仅将该书加入 `ignored_books` 在阅读馆与列表中隐藏，**严禁删除用户本地磁盘上的 `.md` 原文件**。
- **调用入口**：在阅读馆中悬停书架卡片点击右上角删除图标移出，后续可在顶栏右上角「书库设置」弹窗中按单书解除忽略/恢复显示或全部恢复；也可通过 HTTP/桥接命令（`remove-book` / `restore-book`）、DeepSeek Harness 宿主工具动作（`reading_gallery` 的 `remove_book` / `restore_book`），或直接编辑 `~/.reading-synthesis/config.json` 中的 `ignored_books` 条目完成移出与恢复。
