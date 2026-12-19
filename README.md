# Reading Synthesis

一套用于个人深度阅读的 AI Skill 与本地阅读看板。它帮助你将散落在微信读书、Kindle、得到、Apple Books 等平台的划线和想法收拢起来，在对话中结合原书上下文理清脉络、整理成结构化读书笔记，并在本地看板中集中浏览和回顾。

---

## 一、Skill 能做什么

日常的划线同步、深度讨论、笔记撰写都在 AI 对话中通过本 Skill 完成：

1. **汇总多平台划线与想法**
   支持微信读书（接口同步或直接粘贴导出文本）、Kindle（Notebook HTML/CSV 或 `My Clippings.txt`）、得到图书、Apple Books（macOS 本地只读导入）、Readwise 导出的 CSV 及通用文本粘贴。所有原始划线、过程记录和封面缓存均存放在本地 `~/.reading-synthesis/`，避免在常用笔记软件里产生大量零散碎片文件。
2. **结合原书上下文整理单书笔记**
   整理一整本书时，若本机已有对应的 EPUB、PDF、AZW3 电子书或匹配到公版书源，Skill 会自动对齐划线并提取前后段落，再与你逐个讨论核心问题；手头暂时没有电子书时，也可以直接基于目录、全部划线与个人想法展开讨论。最终每本书沉淀为一份按思考主线组织的单书主文档，文末完整保留全部原始划线。
3. **跨书主题阅读与思辨书单**
   围绕同一议题，可将书架上 2 本及以上的相关书目放在一起，梳理思想演进脉络、对比各书核心观点与分歧，并针对已有书架的视角盲区，补充持相反或不同立场的延伸阅读书单。
4. **导出到常用笔记软件**
   支持将整理好的笔记导出为 Obsidian Markdown（保留文末 `## 我的补充` 手写区，永不覆盖）、Notion、flomo、印象笔记（`.enex`）、Word（`.docx`）以及单文件离线 HTML。

---

## 二、本地阅读看板（书斋）

整理完成的书库与笔记文件夹可通过本地阅读看板安静浏览，包含三个页面：

- **书架**：按阅读时间从新到旧排列已读书目，自动提取书封主色并配柔和封面水印，展示书名、作者、两行书目简介与完整封面。支持堆叠与展开两种视图、按年份/月份/主题筛选；点击右上角「书库设置」可随时切换本地笔记目录，或查看与恢复已移出书架的书目。点击任意卡片可进入单书阅读页，切换查看「整理成稿」与「原始划线」，并提供微信读书与豆瓣读书直链。
- **主题阅读**：左侧为分类目录与关键词搜索（窄屏自动收起为抽屉），顶部展示该主题关联书封，正文按「思想脉络」「核心主张」「核心分歧」「综合判断」依次展开。思想脉络图支持全屏缩放、平移与上下游高亮；正文中的引文编号悬停或点击即可查看原书摘录与个人批注。
- **思辨书单**：展示与已读书目形成观点对照的推荐书目，呈现中英文书名、作者与出版社、核心观点对比说明，以及豆瓣读书和微信读书直链。

看板支持三种打开方式：

- **本地浏览器服务**：运行 `reading-synthesis serve`，在浏览器中实时查看。
- **单文件离线网页**：运行 `reading-synthesis gallery`，生成包含封面与全部内容的单个 `.html` 文件，可直接发送、收藏或离线打开。
- **DeepSeek Harness 桌面端插件**：在 `dsh-plugin/` 中注册后，可直接在侧栏面板打开，并自动感知书库和笔记目录变动刷新内容。

---

## 三、快速安装

### 环境要求

- Python 3.10 及以上版本
- 仅运行本地阅读看板**不需要安装 Node.js**（已内置编译好的前端页面与示例书封）

### 1. 安装本体

```bash
git clone https://github.com/sysuyep/reading-synthesis.git
cd reading-synthesis
pip install .
```

安装完成后，可以先运行示例模式查看看板效果（内置 5 本书目、2 篇主题阅读与 3 本思辨书单）：

```bash
reading-synthesis --demo serve
```

浏览器会自动打开 `http://127.0.0.1:8765`。

### 2. 在 AI 客户端中安装 Skill

将本仓库目录复制或软链接到你所用 AI 工具的 Skill 目录即可生效，常见路径示例：

```bash
# Claude Code / Codex / Cursor / Antigravity 等常用路径（按实际工具任选其一）
ln -s /path/to/reading-synthesis ~/.agents/skills/reading-synthesis
# 或 ~/.codex/skills/reading-synthesis
# 或 ~/.claude/skills/reading-synthesis
```

如果使用的客户端支持 MCP（模型上下文协议），推荐同时添加以下配置，让 AI 直接读写本地书库与导出笔记：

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

### 3. 可选：安装 DeepSeek Harness 桌面端看板插件

如果使用 DeepSeek Harness 桌面端，可在安装完 Python 包后执行：

```bash
cd dsh-plugin
npm run register:apply
```

---

## 四、安装后在 Skill 端首次需要做什么

装好 Skill 后，直接在 AI 对话中发一句自然语言即可启动，例如：

- “帮我初始化一下阅读整理环境”
- “帮我同步微信读书的划线”
- “整理一下我刚读完的这本书”

**首次使用时**，Skill 会自动检查本机是否存在 `~/.reading-synthesis/config.json`。若尚未初始化，会一次性向你确认以下几项基础设置（只需填写当下会用到的部分，其余留空后续随时补充）：

1. **平时用哪些阅读平台**
   例如微信读书（可配置 `WEREAD_API_KEY` 配合 `weread-skills` 自动增量同步，也可以直接复制粘贴 App 导出的笔记文本）、Kindle、得到或 Apple Books。
2. **笔记最终保存到哪里**
   填写你的本地笔记文件夹路径（例如 Obsidian 库里的 `阅读/` 文件夹），或按需填写 Notion、flomo 等导出目标。
3. **可选：本地电子书目录与查书链接**
   如果你在电脑里存有无加密的 EPUB、PDF、AZW3 电子书，或自建了私人书库（如 Calibre-Web 等 OPDS 开放出版物目录），可以把路径填进去，后续整理整本书时会自动匹配原文上下文；没有也可以直接跳过。

完成这一次初始化后，配置会保存在本机 `~/.reading-synthesis/`，之后所有对话都会直接跳过引导，按你的需求直接执行。常见对话示例：

- “同步一下最近微信读书的划线，顺便更新书架”
- “帮我深度整理《塞氏企业》这本书的笔记”
- “围绕组织放权这个话题，把《塞氏企业》和《不拘一格》放在一起做一篇主题阅读”
- “根据我最近的阅读书架，生成一份思辨书单”
- “打开我的个人阅读看板” / “导出成单文件离线网页”

---

## 五、常用命令行参考

日常大多直接在 AI 对话中完成，必要时也可以在终端手动运行：

```bash
# 启动本地阅读看板（读取本地书库）
reading-synthesis serve

# 启动本地阅读看板（直接读取指定 Obsidian / Markdown 笔记文件夹）
reading-synthesis serve --vault "/path/to/Obsidian/阅读"

# 生成单文件离线 HTML 看板（加 --fetch-covers 可联网补全缺失书封与豆瓣链接）
reading-synthesis gallery --vault "/path/to/Obsidian/阅读" --out ./reading-gallery.html

# 导入本地笔记文件（自动识别微信读书文本、Kindle、得到、Readwise 等）
reading-synthesis import "/path/to/My Clippings.txt"

# macOS 只读导入本机 Apple Books 全部划线与批注
reading-synthesis import --apple-books

# 将指定书目导出至 Obsidian / Notion / flomo / 印象笔记 / Word / HTML
reading-synthesis export <book_id> --target obsidian --out "/path/to/ObsidianVault"
```

---

## 六、仓库结构与数据存放

```text
reading-synthesis/
├── SKILL.md                     # Skill 主说明
├── references/                  # 首次引导、导入指引、深谈与写作规范
├── src/reading_synthesis/       # 核心代码、看板数据构建、离线单页生成与 MCP 服务
├── web/                         # 阅读看板前端源码（React + TypeScript + Vite）
├── dsh-plugin/                  # DeepSeek Harness 桌面端插件
├── scripts/                     # 零依赖独立 Python 脚本（电子书入库、对齐与检索）
├── demo-data/                   # 示例书房演示数据
└── tests/                       # 单元测试与端到端测试
```

- **本地数据隔离**：所有个人划线、数据库、封面缓存与配置文件均存放在本机 `~/.reading-synthesis/` 目录，与代码仓库完全分开，无云端上传或遥测。
- **开源协议**：本项目基于 [MIT License](LICENSE) 开源。
