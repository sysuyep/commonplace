#!/usr/bin/env bash
set -euo pipefail

# Commonplace 一键安装脚本
# - 自动将 Skill 链接至本机已使用的 AI 工具目录（~/.agents/skills、~/.claude/skills、~/.codex/skills）
# - 安装本地 commonplace 命令（用于本地阅读看板、离线 HTML、多平台导入导出与可选 MCP 服务）
# - 若检测到 DeepSeek Harness 桌面端，同步注册侧栏「书斋」插件

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_ONLY=0
SKIP_DSH=0

for arg in "$@"; do
  case "$arg" in
    --skill-only) SKILL_ONLY=1 ;;
    --no-dsh) SKIP_DSH=1 ;;
    -h|--help)
      cat <<'EOF'
用法: ./install.sh [选项]

选项:
  --skill-only   仅安装 Skill，不安装本地 Python 命令与桌面端插件
  --no-dsh       跳过 DeepSeek Harness 桌面端插件注册
  -h, --help     显示帮助信息
EOF
      exit 0
      ;;
    *)
      echo "未知参数: $arg（运行 ./install.sh --help 查看说明）" >&2
      exit 1
      ;;
  esac
done

link_skill_dir() {
  local base_dir="$1"
  local target="${base_dir}/commonplace"
  local legacy="${base_dir}/reading-synthesis"
  mkdir -p "$base_dir"
  if [ -L "$legacy" ]; then
    rm -f "$legacy"
    echo "[Skill] 已清理旧名软链接: $legacy"
  fi
  if [ -L "$target" ]; then
    ln -sfn "$REPO_DIR" "$target"
    echo "[Skill] 已更新软链接: $target -> $REPO_DIR"
  elif [ -e "$target" ]; then
    echo "[Skill] 已存在非软链接目录，保持原样未覆盖: $target"
  else
    ln -s "$REPO_DIR" "$target"
    echo "[Skill] 已安装软链接: $target -> $REPO_DIR"
  fi
}

echo "=== 1. 安装 Skill ==="
LINKED_ANY=0
for parent in "$HOME/.agents" "$HOME/.claude" "$HOME/.codex"; do
  if [ -d "$parent" ]; then
    link_skill_dir "${parent}/skills"
    LINKED_ANY=1
  fi
done
if [ "$LINKED_ANY" -eq 0 ]; then
  link_skill_dir "$HOME/.agents/skills"
fi

if [ "$SKILL_ONLY" -eq 1 ]; then
  echo ""
  echo "Skill 安装完成。现在可以在对话中直接使用 commonplace。"
  exit 0
fi

echo ""
echo "=== 2. 安装本地阅读看板与命令行工具 ==="
if ! command -v python3 >/dev/null 2>&1; then
  echo "未检测到 python3，已跳过本地命令安装（Skill 仍可正常使用）。" >&2
else
  VENV_DIR="${REPO_DIR}/.venv"
  if [ ! -x "${VENV_DIR}/bin/python" ]; then
    python3 -m venv "$VENV_DIR"
  fi
  "${VENV_DIR}/bin/pip" install --quiet --upgrade pip >/dev/null 2>&1 || true
  "${VENV_DIR}/bin/pip" install --quiet "$REPO_DIR"
  mkdir -p "$HOME/.local/bin"
  ln -sfn "${VENV_DIR}/bin/commonplace" "$HOME/.local/bin/commonplace"
  echo "[CLI] 已安装命令: $HOME/.local/bin/commonplace"
  if [ -d "$HOME/.reading-synthesis" ]; then
    "${VENV_DIR}/bin/python" -c '
from commonplace.config import migrate_legacy_home
res = migrate_legacy_home()
if res.get("migrated"):
    book_count = res.get("book_count", 0)
    print(f"[数据迁移] 已将旧版 ~/.reading-synthesis 无损迁移至 ~/.commonplace（书目 {book_count} 册，旧目录已保留作备份）")
'
  fi
  case ":${PATH}:" in
    *":$HOME/.local/bin:"*) ;;
    *)
      echo "提示: 若终端提示找不到 commonplace，请将 ~/.local/bin 加入 PATH，"
      echo "      或直接运行: ${VENV_DIR}/bin/commonplace serve"
      ;;
  esac
fi

if [ "$SKIP_DSH" -eq 0 ] && [ -f "$HOME/.dsh/profiles/desktop/package.json" ] && command -v node >/dev/null 2>&1; then
  echo ""
  echo "=== 3. 注册 DeepSeek Harness 桌面端「书斋」插件 ==="
  node "${REPO_DIR}/dsh-plugin/scripts/register-dsh.mjs" --upgrade >/dev/null
  echo "[DSH] 已注册至 DeepSeek Harness，重启桌面端后即可在侧栏看到「书斋」。"
fi

echo ""
echo "安装完成："
echo "  - 对话启动：直接说“帮我初始化一下阅读整理环境”或“同步一下微信读书划线”"
echo "  - 体验看板：commonplace --demo serve"
