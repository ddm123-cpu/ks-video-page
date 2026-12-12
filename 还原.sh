#!/bin/bash
# ============================================================
# 一键还原：把备份恢复成可部署状态，并推回 GitHub
# 用法：bash 还原.sh
# ============================================================
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
TARGET="${1:-/root/.codebuddy/artifact/deploy}"
REPO="https://github.com/ddm123-cpu/ks-video-page.git"

echo "==> 备份目录: $HERE"
echo "==> 还原到:   $TARGET"

# 1. 还原源码
mkdir -p "$TARGET"
cp "$HERE/源码/index.html"   "$TARGET/index.html"
cp "$HERE/源码/videos.json"  "$TARGET/videos.json"
echo "    [OK] 源码已还原"

# 2. 还原二维码
if [ -d "$HERE/二维码" ]; then
  mkdir -p /workspace/二维码
  cp -r "$HERE/二维码/"* /workspace/二维码/ 2>/dev/null || true
  echo "    [OK] 二维码已还原到 /workspace/二维码"
fi

# 3. 还原技能
SKILL_DIR="$HOME/.codebuddy/skills/ks-video-qrcode"
if [ -d "$HERE/技能" ]; then
  mkdir -p "$SKILL_DIR"
  cp -r "$HERE/技能/"* "$SKILL_DIR/"
  chmod +x "$SKILL_DIR"/scripts/*.py 2>/dev/null || true
  echo "    [OK] 技能已还原到 $SKILL_DIR"
fi

# 4. 推回 GitHub（需已 gh auth login）
echo "==> 检查 GitHub 登录..."
if ! gh auth status >/dev/null 2>&1; then
  echo "    [跳过] 未登录 GitHub，如需推送请先执行: gh auth login"
  exit 0
fi

cd "$TARGET"
if [ ! -d .git ]; then
  git init -q
  git remote add origin "$REPO"
fi
git config user.name "wb-backup"
git config user.email "backup@local"
git add -A
git commit -q -m "restore: 从备份还原 $(date +%F\ %T)" || echo "    无变更"
export GH_USER=$(gh api user --jq .login)
export GH_TOKEN=$(gh auth token)
git -c credential.helper='!f() { echo username=$GH_USER; echo password=$GH_TOKEN; }; f' push -u origin main
echo "    [OK] 已推送到 $REPO"

# 5. 验证线上
echo "==> 验证线上（等待 Pages 生效，最多 60 秒）..."
URL="https://ddm123-cpu.github.io/ks-video-page/"
for i in $(seq 1 8); do
  code=$(curl -sL --max-time 10 -o /dev/null -w "%{http_code}" "$URL")
  if [ "$code" = "200" ]; then echo "    [OK] $URL 返回 200"; break; fi
  sleep 8
done
echo "==> 还原完成"
