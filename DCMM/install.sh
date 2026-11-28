#!/usr/bin/env bash
# Install a skill from bridgewang-skills into the local WorkBuddy skills directory.
# Usage:
#   ./install.sh dcmm-2025-skill
#   ./install.sh dcmm-2025-skill custom-target-name
#   SKILLS_HOME=/path/to/skills ./install.sh dcmm-2025-skill

set -euo pipefail

REPO_RAW="https://raw.githubusercontent.com/airforcebridge/bridgewang-skills/main"

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <skill-dir> [target-name]" >&2
  echo "Example: $0 dcmm-2025-skill" >&2
  exit 1
fi

SKILL_DIR="$1"
TARGET_NAME="${2:-$SKILL_DIR}"

if [ -n "${SKILLS_HOME:-}" ]; then
  SKILLS_ROOT="$SKILLS_HOME"
elif [ -d "$HOME/.workbuddy/skills" ] || [ -n "${WORKBUDDY:-}" ]; then
  SKILLS_ROOT="$HOME/.workbuddy/skills"
else
  SKILLS_ROOT="$HOME/.workbuddy/skills"
fi

mkdir -p "$SKILLS_ROOT"
DEST="$SKILLS_ROOT/$TARGET_NAME"

if [ -e "$DEST" ]; then
  echo "目标已存在：$DEST" >&2
  echo "如需覆盖，请先手动删除该目录后重试。" >&2
  exit 1
fi

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

echo "下载技能清单..."
if command -v curl >/dev/null 2>&1; then
  curl -fsSL "$REPO_RAW/$SKILL_DIR/SKILL.md" -o "$TMP/SKILL.md" || {
    echo "下载失败：请检查技能名是否正确，或网络是否可访问 GitHub。" >&2
    exit 1
  }
elif command -v wget >/dev/null 2>&1; then
  wget -q "$REPO_RAW/$SKILL_DIR/SKILL.md" -O "$TMP/SKILL.md" || {
    echo "下载失败：请检查技能名是否正确，或网络是否可访问 GitHub。" >&2
    exit 1
  }
else
  echo "需要 curl 或 wget 才能下载。" >&2
  exit 1
fi

echo "克隆仓库以获取完整文件..."
git clone --depth 1 https://github.com/airforcebridge/bridgewang-skills.git "$TMP/repo" >/dev/null 2>&1 || {
  echo "克隆失败：请确认已安装 git 且可访问 GitHub。" >&2
  exit 1
}

if [ ! -d "$TMP/repo/$SKILL_DIR" ]; then
  echo "仓库中找不到技能目录：$SKILL_DIR" >&2
  exit 1
fi

cp -r "$TMP/repo/$SKILL_DIR" "$DEST"
echo "已安装：$DEST"
echo "重开一个会话刷新技能列表后即可使用。"
