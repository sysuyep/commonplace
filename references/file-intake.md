# 全文获取与文件接收

## 核心顺序：先收齐全部划线，再确认全文来源

整理整本书前，先收齐目标书目的**全部**个人划线与想法（不截断、不抽样），随后准备可检索全文并恢复每条划线的上下文，最后再组织初步理解与候选议题。

仅当用户明确选择「D. 暂不提供全文」时，才基于目录、全部划线与个人想法展开整理，并在输出中如实注明未覆盖未划线正文。

## 一、检索本地书库与生成查书入口

在请用户提供电子书前，先利用已有可靠书目信息完成检索检查：

1. **汇总书目元数据**：优先使用已导入书目或阅读平台明确返回的 ISBN、书名、作者、译者、出版社与出版时间。
2. **检索自有书源并生成查书链接**：
   - 使用 MCP 或命令行时，调用 `resolve_book_sources(book_id)` 或 `commonplace resolve <book_id>`，一并返回用户已配置的查书链接、本地电子书库命中结果、私人书库命中结果以及公版书源（维基文库、古登堡计划、Standard Ebooks）检索结果。
   - 使用独立脚本时，保存书目元数据 JSON 并运行：
     ```bash
     python3 "${SKILL_DIR}/scripts/build_book_links.py" \
       --book-json /path/book_info.json \
       --config ~/.commonplace/providers.json \
       --format markdown
     ```
3. **ISBN 使用规则**：
   - 仅采用平台明确返回的 ISBN，或在平台缺失时由用户确认的 ISBN。
   - 严禁为生成链接先要求电子书，严禁把后来导入的电子书 ISBN 反向覆盖平台版本，也严禁仅凭书名猜测 ISBN。
   - 同名书、不同译者、修订版或不同装帧无法唯一确定时，先向用户核对版本。
4. **链接说明边界**：直链仅依据书目元数据拼接生成，不代表目标网站必然收录，也不替代后续版本对齐与质量检查；未启用外部站点时不输出脚本内部提示。

## 二、全文确认环节（一次性 A/B/C/D 选择）

若用户尚未提供电子书文件或路径，且本地电子书库未命中高置信无加密全文，则在展示书目信息与查书入口后暂停，一次性提供以下四项供用户选择：

> 已取得本书的书目信息与全部个人划线。为了完整恢复划线的上下文，请确认接下来的全文来源：
>
> **A. 已有电子书文件**：直接上传或提供无加密 EPUB、AZW3、PDF 的本地绝对路径或云盘文件。
> **B. 暂无电子书文件**：可先打开上方查书入口；自行取得文件后再提供。
> **C. 只有纸质书**：可提供相关页面的扫描件或清晰拍照页，并在确认后做文字识别（可附带口述想法转写）。
> **D. 暂不提供全文**：先按目录、全部划线和个人想法整理基础稿，并在输出中注明语境范围。

### 分支处理规则

- **用户已提供文件，或本地电子书库命中并获确认**：直接进入 `book_ingest.py` 质量检查与 `align_weread.py` 版本对齐，不重复询问。
- **用户选择 B**：停在全文准备阶段，等待用户取得文件后再继续，不提前生成整书总结。
- **用户选择 C**：仅处理用户主动提供的扫描件或照片，执行文字识别前先征得确认；识别或手录后的局部原文通过 `commonplace patch-context <book_id> (--text TEXT | --file PATH) [--evidence-id ID] [--source-label LABEL] [--level L2_snippet|L4_photo_voice]` 或 MCP `patch_book_context` 写入。局部补录仅提升对应条目的语境依据，不改变同书其他未补录条目的依据标注。
- **用户选择 D**：基于目录、全部划线与个人想法展开讨论和整理，如实说明未阅读完整正文；若用户后续主动补充某段原文，通过 `patch-context` 或 `patch_book_context` 并入对应划线上下文。

## 三、提取全文、对齐划线与语境标注

取得可用电子书后，按以下方式本地建索引并提取每条划线的上下文（不把整本电子书反复塞入对话上下文）。使用本地书库时可直接调用 `commonplace align <book_id> --ebook /absolute/path/book.epub [--before 2] [--after 3] [--max-attach N] [--confirmed]` 或 MCP `align_book_fulltext`；使用独立脚本时按以下步骤执行：

```bash
# 1. 提取章节、段落并建立本地 SQLite 检索索引（原文件只读）
python3 "${SKILL_DIR}/scripts/book_ingest.py" /absolute/path/book.epub \
  --cache-root ~/.commonplace/cache/books

# 2. 对齐全部平台划线（默认覆盖全部命中条目；55%-85% 或译本差异须确认后加 --confirmed）
python3 "${SKILL_DIR}/scripts/align_weread.py" \
  --manifest /path/manifest.json \
  --paragraphs /path/paragraphs.jsonl \
  --bookmarks /path/bookmarks.json \
  --out /path/alignment.json \
  --context-out /path/contexts.json

# 3. 为全部已确认对齐的划线构建按原书章节顺序排列的上下文包
python3 "${SKILL_DIR}/scripts/build_context.py" \
  --paragraphs /path/paragraphs.jsonl \
  --alignment /path/alignment.json \
  --before 2 --after 3 \
  --out /path/context.md
```

完成后，在讨论开场与单书笔记头部如实标注三类语境依据之一：

- **全文对齐语境**：电子书质量合格且版本匹配可靠（见 [edition-alignment.md](edition-alignment.md)），可形成全书回顾与完整上下文分析。
- **旧版或部分主体语料**：主体章节匹配可靠，新版新增或未匹配段落单独标注，不借旧版上下文强行解释。
- **基础稿（目录与全部划线）**：仅在用户选择 D 时使用，依据目录、全部划线、个人想法与公开书目信息整理，明确说明未覆盖未划线正文。

## 四、文件处理与多候选排序

### 本地文件与云盘文件

- 解析前核查文件存在且扩展名与文件格式一致，严格只读处理，不改名、不移动用户原文件，也不将电子书原文件写入外部笔记目录。
- 按文件 SHA-256 校验值复用缓存，默认仅将提取文本、索引与质检报告写入缓存目录。
- 若文件位于云盘且当前环境具备授权读取能力，先下载至本轮临时目录再调用 `book_ingest.py`，严禁在笔记中记录带临时凭证的下载链接；无法直接读取时请用户下载至本地后提供路径。

### 多个候选文件排序

同时存在多个候选文件时先逐一质检，按以下优先级排序，仅展示最优的 2–3 个候选并说明关键差异：

1. ISBN、出版社、译者与出版时间一致度；
2. 目录结构与平台划线匹配率；
3. 文件完整性与文本质量（见 [quality-checks.md](quality-checks.md)）；
4. 格式优先级：EPUB > AZW3 > 文字版 PDF > 扫描版 PDF。

## 五、安全边界

- 不执行电子书中嵌入的脚本、宏或外部程序。
- 不绕过 DRM、密码、付费墙或访问控制。
- 不自动抓取、托管、上传或代为下载受版权保护的电子书文件。
