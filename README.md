# Reading Synthesis

一套用于个人深度阅读的 Skill 与本地阅读看板。

## 为什么要做这个 Skill

现在很多人习惯在地铁、通勤路上用微信读书、Kindle 等看电子书。阅读时顺手划线很方便，却很难停下来打字写评论和反思。过一段时间再回头看，虽然书里攒了很多划线和摘录卡片，但往往已经忘了作者原本的论证逻辑和思考路径；只靠翻看一条条孤立的句子，也很难真正触发反思。

真正读懂一本书，往往发生在充分的对话和理解式剖析里。把零散的划线放回原书上下文，围绕书中的核心观念反复追问、辨析前提、对照自己的实际经验——当你把这些关键问题聊透并真正理解之后，你不需要去背每一条笔记写了什么，这些消化过的想法会自然留在你的深层记忆里，成为随时可以调用的判断。

Reading Synthesis 围绕这个过程而建：先把多平台零散的划线收拢并放回原书语境，通过充分对话帮你把核心观点想明白，再将讨论后的理解整理成结构清晰的单书笔记、跨书主题阅读和思辨书单，最后在本地阅读看板里安静回顾。

---

## 一、这个 Skill 能做什么

日常的划线同步、深度讨论与笔记整理都在对话中通过本 Skill 完成：

1. **汇总多平台划线，找回原书上下文**
   支持微信读书（接口增量同步或直接粘贴导出文本）、Kindle（Notebook HTML/CSV 或 `My Clippings.txt`）、得到图书、Apple Books（macOS 本地只读导入）、Readwise 导出的 CSV 及通用文本粘贴。整理整本书时，如果本地已有对应的 EPUB、PDF、AZW3 电子书或匹配到公版书源，Skill 会自动对齐划线并提取前后段落，还原作者原本的论证语境；手头暂时没有电子书时，也可直接基于目录、全部划线与个人想法展开讨论。
2. **以充分对话做理解式剖析，沉淀单书主文档**
   Skill 会先从你的全部划线中归纳出关注主线和候选议题，再与你围绕关键问题展开多轮探讨——理清因果链条、检验隐含前提和反例、结合你的现实处境推演适用边界。讨论充分后再整理成稿，每本书沉淀为一份按思考主线组织的连续文档，文末完整保留全部原始划线。所有过程记录和缓存留在本地 `~/.reading-synthesis/`，外部笔记工具里只保留干净的成稿。
3. **跨书主题阅读与思辨书单**
   读过几本同一议题的书后，可以把 2 本及以上的书放在一起做主题阅读，梳理思想演进脉络、对照各书的核心主张与分歧；也可以基于现有书架的视角偏好，生成包含相反或补充立场的思辨书单，拓宽思考边界。
4. **导出到常用笔记软件**
   整理好的笔记支持导出至 Obsidian（保留文末 `## 我的补充` 手写区，更新时不覆盖）、Notion、flomo、印象笔记（`.enex`）、Word（`.docx`）以及单文件离线 HTML。

---

## 二、本地阅读看板（书斋）

思考和讨论在 Skill 对话中完成，本地阅读看板专门负责安静的浏览与回顾，包含三个页面：

- **书架**：按阅读时间从新到旧排列已读书目，自动提取书封主色并配柔和封面水印，展示书名、作者、两行书目简介与完整封面。支持堆叠与展开两种视图、按年份/月份/主题筛选；点击右上角「书库设置」可切换本地笔记目录，或查看与恢复已移出的书目。点击卡片进入单书阅读页，切换查看「整理成稿」与「原始划线」，并提供微信读书与豆瓣读书直链。
- **主题阅读**：左侧为分类目录与关键词搜索（窄屏自动收起为抽屉），顶部展示该主题关联书封，正文按「思想脉络」「核心主张」「核心分歧」「综合判断」展开。思想脉络图支持全屏缩放、平移与上下游高亮；正文中的引文编号悬停或点击即可查看原书出处与个人批注。
- **思辨书单**：集中呈现与已读书目形成观点对照的延伸书目，展示中英文书名、作者与出版社、核心观点对比说明，以及豆瓣读书和微信读书直链。

看板支持三种打开方式：

- **本地浏览器服务**：运行 `reading-synthesis serve`，在浏览器中实时查看。
- **单文件离线网页**：运行 `reading-synthesis gallery`，生成包含封面与全部内容的单个 `.html` 文件，方便保存、转发或离线打开。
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

### 2. 安装 Skill

将本仓库目录复制或软链接到你所用工具的 Skill 目录即可生效，常见路径如下：

```bash
# 按你实际使用的工具任选其一
ln -s /path/to/reading-synthesis ~/.agents/skills/reading-synthesis
# 或 ~/.codex/skills/reading-synthesis
# 或 ~/.claude/skills/reading-synthesis
```

如果使用的客户端支持 MCP（模型上下文协议），推荐同时添加以下配置，方便在对话中直接读写本地书库与导出笔记：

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

装好 Skill 后，在对话中直接发一句自然语言即可启动，例如：

- “帮我初始化一下阅读整理环境”
- “同步一下我微信读书的划线”
- “我想聊聊刚读完的这本书”

**首次使用时**，Skill 会检查本机是否存在 `~/.reading-synthesis/config.json`。若尚未初始化，会一次性向你确认三项基础设置（只需填写当下会用到的部分，其余留空后续随时补充）：

1. **平时用哪些阅读平台**
   例如微信读书（配置 `WEREAD_API_KEY` 配合 `weread-skills` 自动增量同步，或直接复制粘贴 App 导出的笔记文本）、Kindle、得到或 Apple Books。
2. **笔记最终保存到哪里**
   填写保存整理成稿的本地文件夹路径（例如 Obsidian 库里的 `阅读/` 文件夹），或按需填写 Notion、flomo 等导出目标。
3. **可选：本地电子书目录与查书链接**
   如果电脑里存有无加密的 EPUB、PDF、AZW3 电子书，或自建了私人书库（如 Calibre-Web 等 OPDS 开放出版物目录），可以把路径填进去，整理整本书时会自动匹配原书上下文；没有也可以直接跳过。

完成这一次初始化后，配置会保存在本机 `~/.reading-synthesis/`，之后所有对话都会自动跳过引导，按你的需求直接开始。常见对话示例：

- “同步一下最近微信读书的划线，顺便更新书架”
- “把《塞氏企业》的划线调出来，结合原书把核心观点聊透，再整理成笔记”
- “围绕组织放权这个话题，把《塞氏企业》和《不拘一格》放在一起做一篇主题阅读”
- “根据我最近的阅读书架，生成一份思辨书单”
- “打开我的个人阅读看板” / “导出成单文件离线网页”

---

## 五、常用命令行参考

日常大多在对话中完成，需要时也可以在终端手动运行：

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
