# Commonplace 架构与定稿清单（REPO-MAP）

> 任何协作者或执行助手开工前须先阅读本文件，并在实际写入目录执行 `git worktree list --porcelain`、`git branch --show-current` 与 `git status --short`，核实仓库归属、当前分支与未提交改动。

## 一、唯一正式主干与仓库现状

- **唯一正式仓库**：`sysuyep/commonplace`（`https://github.com/sysuyep/commonplace.git`）。
- **工作树角色分工**：
  - **主工作树（仓库根目录）**：承载正式主干代码与本地运行入口；
  - **独立子工作树（`shared-core` / `study-dashboard` / `reading-skill`）**：按模块边界隔离并行开发，保持各模块提交清晰。
- **唯一正式主干与分支对齐**：
  - 唯一正式主干为 `main`；本地运行入口分支 `v2` 与 `main` 对齐至同一提交，远端 `origin/main` 与 `origin/v2` 保持同步对齐。
  - PR #1（`cb7cb56`）已合入 `main`，汇总三条功能分支全部三批修复及评审修复；原 `v2` 的 `install.sh` Python f-string 引号语法修复已拣选合入主线（`3fbf4ac`）。
  - 已合并的临时集成分支 `feat/reading-skill-and-dashboard-hardening` 已按授权从本地与远端清理；当前仓库尚未创建任何 Git 标签。
- **跨模块整合规范**：跨模块整合必须回到唯一正式主干按模块分支合并，禁止绕开主干从旧提交另建平行集成工作树。

## 二、模块与分支映射表

| 模块 | 分支名 | 工作树角色 | 核心源码入口 | 关键提交 | 当前状态 |
| --- | --- | --- | --- | --- | --- |
| 主干与运行入口 | `main`（`v2` 对齐同提交） | 主工作树（仓库根目录） | `install.sh`、`package.json`、`pyproject.toml`、`dsh-plugin/index.js` | `3fbf4ac`（已合入 PR #1 `cb7cb56` 与 `install.sh` 修复） | 唯一正式主干，本地与远端 `main` / `v2` 同步对齐 |
| 共用功能核心（`shared-core`） | `feature/shared-core` | 独立子工作树（`shared-core`） | `src/commonplace/storage/repository.py`、`src/commonplace/exporters/notion.py`、`src/commonplace/mcp_server/server.py`、`src/commonplace/cli.py`、`src/commonplace/ingestors/sync_service.py` | `10595f9` | 已定稿并合入 `main`（含 PR #1 评审修复） |
| 书斋看板与桌面插件（`study-dashboard`） | `feature/study-dashboard` | 独立子工作树（`study-dashboard`） | `web/src/App.tsx`、`web/src/styles.css`、`web/src/components/FolderModal.tsx`、`dsh-plugin/client-src/plugin-client.js`、`dsh-plugin/bridge.py`、`src/commonplace/gallery/site_builder.py`、`src/commonplace/gallery/vault_reader.py` | `fa31e84` | 已定稿并合入 `main`（含方案 A 弹窗与顶栏图标重构） |
| 阅读 Skill 与脚本（`reading-skill`） | `feature/reading-skill` | 独立子工作树（`reading-skill`） | `SKILL.md`、`scripts/sync_evidence.py`、`scripts/book_ingest.py`、`scripts/align_weread.py`、`scripts/build_context.py`、`scripts/search_book.py`、`references/` | `c17d580` | 已定稿并合入 `main`（三批脚本修复与主指令精简） |

- **零重叠边界核实**：三条功能分支均已合入 `main`，相对共同起点 `f16715c` 的改动文件数分别为 `feature/shared-core` 38 个、`feature/study-dashboard` 21 个、`feature/reading-skill` 15 个，两两严格零文件重叠。
- **脚本实际命名核对**：电子书解析与索引入口为 `scripts/book_ingest.py`，微信读书划线与原文对齐入口为 `scripts/align_weread.py`，划线同步与证据索引入口为 `scripts/sync_evidence.py`。

## 三、已定稿不可推翻清单

以下视觉、交互与核心数据约定均已通过确认与回归核查，**只允许直接复用或局部微调，禁止重写替换**：

1. **书斋看板主体视觉与 3D 书架动效**：
   - 首页 6 册以上 3D 叠层书架、展开切换，以及各页既定视觉布局与动效。
   - 源码路径：`web/src/App.tsx`、`web/src/styles.css`。
2. **方案 A 极简居中「书库设置」弹窗**：
   - 40px 固定单行路径输入框、无多行文本框、已移除底部单文件离线网页跳转入口、可折叠暖色 1px 目录差异细条、固定头尾底栏。
   - 源码路径：`web/src/components/FolderModal.tsx`、`dsh-plugin/client-src/plugin-client.js`、`web/src/styles.css`。
3. **顶栏右上角纯图标化设计**：
   - 32x32 齿轮设置按钮与刷新按钮，仅在示例书房模式显示轻标注，离线快照页显示静态只读标签。
   - 源码路径：`web/src/App.tsx`、`dsh-plugin/client-src/plugin-client.js`、`src/commonplace/gallery/site_builder.py`。
4. **移出确认框与弹窗安全交互**：
   - 移出书目默认采用可撤销软隐藏；弹窗支持 `onClose` 与遮罩点击关闭，并在提交或加载期间启用 `Esc` 忙碌保护。
   - 源码路径：`web/src/App.tsx`、`web/src/components/FolderModal.tsx`、`dsh-plugin/client-src/plugin-client.js`。
5. **共用核心数据保护约定**：
   - 演示模式与正式书库严格隔离、旧版 `source_uid` 升级原地迁移、Notion 第 0 批建页指纹核对，以及 `clear_threads=True` 在无新对话线程时仍执行清空语义。
   - 源码路径：`src/commonplace/storage/repository.py`、`src/commonplace/exporters/notion.py`、`src/commonplace/mcp_server/server.py`。

## 四、试验与废弃分支规范

- **当前现状**：当前暂无 `exp/` 试验分支或废弃留档分支；已合并的临时集成分支 `feat/reading-skill-and-dashboard-hardening` 已按授权从本地与远端清理。
- **试验隔离规则**：后续视觉探索、动效试做或技术验证须统一以 `exp/<任务>` 前缀创建独立工作树，确认采用后再将确切文件合入正式模块分支，禁止与正式功能分支混排。
- **合并后清理**：临时集成分支在合并入 `main` 并核实无遗漏提交后，须取得明确授权再从本地与远端删除，避免长期残留。

## 五、运行、测试与数据安全红线

1. **Python 隔离测试**：统一使用仓库虚拟环境 `.venv/bin/python`，并以 `env -i` 隔离 `HOME` 与 `TMPDIR`，禁止在未隔离环境下读写本机真实数据目录：
   ```bash
   env -i PATH="$PATH" HOME="$(mktemp -d)" TMPDIR="$(mktemp -d)" PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q
   ```
2. **桌面插件与前端构建验证**：
   ```bash
   npm run build:dsh && npm run test:dsh
   cd web && npm run build
   ```
3. **个人数据与凭据禁区**：严禁读取、修改或引用用户真实 `~/.commonplace`、真实 Obsidian 笔记目录及微信读书、Notion、flomo 等外部账号凭据；公开仓库文档、测试样例与日志严禁写入本机真实用户名、个人磁盘目录路径、密钥或私人书名。
4. **高风险版本操作须先授权**：远端推送、合并或关闭 PR、删除分支、打标签及修改宿主安装配置前，必须先取得明确授权；禁止对公共分支执行强推（`--force` / `--force-with-lease`）。
