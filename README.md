# Reading Synthesis 2.0

**个人阅读思考与思想体检引擎** —— 把散落在微信读书、Kindle、得到图书、Apple Books 里的阅读划线，转化为有脉络的深度思考、跨书圆桌交锋与年度认知复盘，再按各笔记软件的原生习性整洁沉淀。

延续 1.0 经实战打磨的四步深度阅读方法论（**回看原文 → 定方向 → 深入展开 → 提炼收束**），2.0 围绕普通读者的四个核心痛点完成全面升级：

1. **终结笔记软件零散混乱**：把高频变动的思考过程（原始划线、多轮深谈、临时延伸灵感、跨书候选关联）全部留在本地 SQLite 数据库；输出到外部笔记软件的始终只有**一本书一份连续主文档 + 经你确认晋升的极少数常青跨书专题**。
2. **多阅读平台统一接入**：支持微信读书（零配置粘贴纯文本 / 官方接口同步）、Kindle（`My Clippings.txt` 自动去重拆多书 / Notebook HTML 与 CSV）、得到图书（导出文本 / 网页端本地导出脚本）、Apple Books（macOS 本地只读直连 / 共享文本）、Readwise CSV、Kobo、多看与万能粘贴。
3. **四级合规语境，免去强制寻找电子书**：默认从 **L1 公开信息 + 目录 + 官方热门划线** 零门槛启动；支持 **L2 关键句局部粘贴或截图补段**；支持 **L3 公版书开放接口自动定位（维基文库 / 古登堡计划 / Standard Ebooks）、自有本地或 OPDS 书库匹配与正规书目直链模板**；以及 **L4 纸质书拍照与语音想法**。
4. **一次思考，六大平台原生投影**：同步适配 **Obsidian（含原生 `.canvas` 跨书关系白板、永不覆盖手写区）**、**Notion 数据库**、**flomo 精选短卡**、**印象笔记 `.enex`**、**Word（`.docx`）** 与 **杂志级离线单页 HTML 报告**。

---

## 两大核心体验

### 1. 多书圆桌对话（Cross-Book Roundtable）

抛出一个困扰你的现实难题，从个人书库中勾选 2 至 4 本书同场展开三轮结构化交锋（第一轮立论视角 → 第二轮边界质询 → 第三轮综合行动框架）。

系统先从每本书的真实划线中检索并分配连续证据编号（`[E-1]`、`[E-2]`……），并在落盘前逐条核验全部引用编号。点击文中任意松烟青色编号，即可展开**原文溯源笺**，查看原书书名、作者、章节、逐字原文与你当年写下的批注，一键沉淀为常青跨书专题。

### 2. 年度阅读思想体检与新年反向书单（Annual Thought Checkup）

汇总一整年或任意时间段的跨平台划线，通过低成本分层归约生成《年度阅读思想体检报告》：

- **年度核心母题与季度节奏**：提炼反复追问的 3 至 5 条主线问题与时间分布；
- **认知演变轨迹**：对照年初与年末在同一议题上的判断迁移；
- **书库内部隐藏冲突**：自动找出在不同书中各自划线却彼此构成张力的观点对，一键拉入多书圆桌当场辩论；
- **思维偏好诊断与新年反向书单**：识别缺少反方校验的高频隐含假设，开出 3 至 5 本用于检验同温层盲区的反向好书，并附带正规公共书目直链；
- **杂志级单页打印网页**：一键打开离线单页人文衬线排版报告，方便珍藏、转发或打印为 PDF。

---

## 极简个人阅读馆（书架 · 主题阅读 · 思辨书单）

思考、追问与笔记整理在对话和技能中完成并写入 Obsidian / Markdown 文件夹；本地 Web 页面、DeepSeek Harness 插件与离线单文件 HTML 专注承担安静的阅读与展示职责：

- **书架**：按阅读时间从最新到最早倒序呈现，采用单列微倾堆叠通透液态玻璃长条，自动从真实出版封面提取主色（纯黑白灰封面保持石板灰质感、相邻同色书目仅做同色系层次微调）并配轻量柔和封面水印，展示白色宋体书名、两行客观书目简介与完整书封；支持微倾堆叠浏览、一键展开与按年份/月份/主题筛选，右上角「书库设置」弹窗统一管理本地笔记目录与已移出书目（支持按单书解除忽略或全部恢复）；点击整张长条进入单栏沉浸式阅读页（含「整理成稿」与「原始划线」切换、微信读书与豆瓣读书双平台直链及关联主题阅读入口）。
- **主题阅读**：左侧提供可折叠分类目录与关键词检索（窄屏自动切换为抽屉），顶部展示关联书封（4 册以内静态居中，5 册及以上支持带阻尼动效的轮播），正文按「一、思想脉络」「二、核心主张」「三、核心分歧」「四、综合判断」展开；思想脉络图支持点击全屏缩放、平移与上下游分支高亮，多书融合论述采用行内编号角标悬停或点击查阅原文引证，文末提供可折叠「原文引证」列表。
- **思辨书单**：围绕已有书架的隐含前提补充相反立场的推荐书目，采用封面色韵柔光横卡，展示中文书名与英文原名、作者与出版社、关联已读书目、单段直述核心观点与差异的对比说明，以及带官方图标的豆瓣读书与微信读书直链。

---

## 3 分钟快速上手

### 环境要求

- Python 3.10 或更高版本（推荐 `uv` 或标准 `pip`）
- 运行本地阅读馆**无需安装 Node.js**（前端构建产物与示例书封已随 Python 包内置）

### 安装与开箱演示（零配置 10 秒体验）

```bash
git clone https://github.com/sysuyep/reading-synthesis.git
cd reading-synthesis
pip install .

# 启动示例书房（内置《穷查理宝典》《投资最重要的事》《塞氏企业》《不拘一格》《工作的意义》5 部书目、2 篇含思想脉络的主题阅读与 3 册思辨书单）
reading-synthesis --demo serve
```

浏览器会自动打开 `http://127.0.0.1:8765`。页面顶部可随时点击文件夹入口切换本地 Obsidian 阅读目录。

### 直接读取你的 Obsidian / Markdown 文件夹

```bash
# 方式一：本地服务实时读取指定文件夹
reading-synthesis serve --vault "/path/to/Obsidian/阅读"

# 方式二：生成单文件离线 HTML（可直接用 WorkBuddy 预览、Codex 静态站点或浏览器打开）
reading-synthesis gallery --vault "/path/to/Obsidian/阅读" --out ./reading-gallery.html

# 需要联网补全本地尚未缓存的真实书封与豆瓣条目直链时，可追加 --fetch-covers
reading-synthesis gallery --vault "/path/to/Obsidian/阅读" --out ./reading-gallery.html --fetch-covers
```

所有个人配置、书封缓存与本地书库均保存在独立目录 `~/.reading-synthesis/`，与代码目录完全分离。

---

## 命令行与 AI 智能体双形态（CLI / MCP / Skill）

本地浏览器工作台、命令行工具、标准模型上下文协议（MCP）服务以及 AI 技能文件 `SKILL.md` 共用同一份本地数据库 `~/.reading-synthesis/library.db`。

### 常用命令行

```bash
# 生成单文件离线阅读馆 HTML（可指定 Obsidian 文件夹或读取本地书库）
reading-synthesis gallery --vault /path/to/Obsidian/阅读 --out ./reading-gallery.html

# 导入任意平台的笔记文件（自动识别微信读书文本 / Kindle / 得到 / Readwise 等）
reading-synthesis import /path/to/My\ Clippings.txt

# macOS 只读直连导入本机 Apple Books 全部标注
reading-synthesis import --apple-books

# 为指定书籍执行公版开放定位、自有书库扫描与书目直链生成
reading-synthesis resolve <book_id>

# 发起多书圆桌对话
reading-synthesis roundtable --question "在分工加速的时代如何守住独立判断？" --books book_a,book_b

# 生成年度阅读思想体检
reading-synthesis checkup --period "2026 年度"

# 导出至 Obsidian / Notion / flomo / 印象笔记 ENEX / Word / HTML
reading-synthesis export <book_id> --target obsidian --out /path/to/ObsidianVault
reading-synthesis export <book_id> --target html_report
```

### 接入 Claude Code / Codex / Cursor / Antigravity（MCP + Skill）

在支持 MCP 的客户端中注册以下 stdio 服务：

```json
{
  "mcpServers": {
    "reading-synthesis": {
      "command": "reading-synthesis",
      "args": ["mcp"]
    }
  }
}
```

也可直接将本仓库放入 AI 编程工具的本地 Skill 目录（如 `~/.codex/skills/reading-synthesis` 或 `~/.agents/skills/reading-synthesis`），由外部智能体直接调用同一套底层工具。

---

## 合规与版权声明

1. **书源检索与内容获取边界**：本项目的默认书源配置（`config/default-providers.json`）仅包含正规公共书目、图书馆目录、公版书库与学术检索网站（豆瓣读书、Open Library、Google Books、WorldCat、维基文库、古登堡计划、Semantic Scholar）。直链模板功能仅依据书目元数据拼接跳转网址，不托管、不上传、不自动下载受版权保护的电子书，也不绕过任何数字版权保护（DRM）或访问验证。
2. **示例数据**：内置的 `demo-data/seed_bundle.json` 包含 5 部商业与组织经典书目的个人笔记示例，仅用于本地演示书架、主题阅读（含思想脉络）与思辨书单排版效果。
3. **数据隐私**：全部个人划线、模型密钥、数据库与导出文件均仅存放在用户本机 `~/.reading-synthesis/` 目录中，本项目不包含任何云端遥测或数据上报服务。

---

## 仓库目录结构

```text
reading-synthesis/
├── src/reading_synthesis/       # 2.0 核心引擎（阅读馆提取 / 单文件 HTML 生成 / 多源输入 / FastAPI / MCP）
├── web/                         # 极简个人阅读馆前端源码（React + TypeScript + Vite）
├── config/                      # 默认公共合规书源与 1.0 兼容空白配置槽位
├── demo-data/                   # 5 部跨书对照示例数据集
├── references/                  # 深度阅读方法论、四级语境规范与多平台导入指引
├── extras/                      # 可选开源轻量浏览器脚本（得到网页端本地导出助手）
├── scripts/                     # 1.0 零依赖 Python 脚本（保持完全向后兼容）
├── SKILL.md                     # AI 技能执行说明
└── tests/                       # 单元测试、契约测试与全链路测试
```

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。
