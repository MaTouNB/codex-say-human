#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
BACKUP_DIR="$CODEX_HOME/backups/use-codex-original"
LOCAL_BIN="${USE_CODEX_BIN_DIR:-$HOME/.local/bin}"

mkdir -p "$CODEX_HOME/hooks" "$CODEX_HOME/skills/worker-discipline" "$LOCAL_BIN"

# 1. Backup original AGENTS.md & hooks.json ONCE (never clobber the true original)
if [ ! -d "$BACKUP_DIR" ]; then
  mkdir -p "$BACKUP_DIR"
  for f in AGENTS.md hooks.json; do
    if [ -e "$CODEX_HOME/$f" ] && [ ! -L "$CODEX_HOME/$f" ]; then
      cp -p "$CODEX_HOME/$f" "$BACKUP_DIR/$f"
      echo "[backup] $CODEX_HOME/$f -> $BACKUP_DIR/$f"
    fi
  done
else
  echo "[backup] 保留首次备份: $BACKUP_DIR"
fi

# 2. Install generic AGENTS.md (+ optional user-private AGENTS.local.md if present)
cp "$ROOT_DIR/config/AGENTS.md" "$CODEX_HOME/AGENTS.md"
if [ -f "$CODEX_HOME/AGENTS.local.md" ]; then
  printf '\n' >> "$CODEX_HOME/AGENTS.md"
  cat "$CODEX_HOME/AGENTS.local.md" >> "$CODEX_HOME/AGENTS.md"
  echo "[ok] Installed $CODEX_HOME/AGENTS.md (已自动合并本地私有规则 AGENTS.local.md)"
else
  echo "[ok] Installed $CODEX_HOME/AGENTS.md"
fi

# 3. Install Config Profile V2 files (layered on top of config.toml without touching config.toml)
for p in worker.config.toml worker-fast.config.toml worker-heavy.config.toml; do
  cp "$ROOT_DIR/config/$p" "$CODEX_HOME/$p"
  echo "[ok] Installed profile $CODEX_HOME/$p"
done

# 4. Install zero-token Stop Guard hook + hooks.json
cp "$ROOT_DIR/hooks/stop-guard.py" "$CODEX_HOME/hooks/stop-guard.py"
chmod +x "$CODEX_HOME/hooks/stop-guard.py"
cp "$ROOT_DIR/config/hooks.json" "$CODEX_HOME/hooks.json"
echo "[ok] Installed Stop Guard hook -> $CODEX_HOME/hooks/stop-guard.py"
echo "[ok] Installed $CODEX_HOME/hooks.json"

# 5. Install worker-discipline skill
cp "$ROOT_DIR/skills/worker-discipline/SKILL.md" "$CODEX_HOME/skills/worker-discipline/SKILL.md"
echo "[ok] Installed skill -> $CODEX_HOME/skills/worker-discipline/SKILL.md"

# 6. Symlink use-codex CLI wrapper
chmod +x "$ROOT_DIR/bin/use-codex"
ln -sf "$ROOT_DIR/bin/use-codex" "$LOCAL_BIN/use-codex"
echo "[ok] Linked $LOCAL_BIN/use-codex -> $ROOT_DIR/bin/use-codex"

echo ""
echo "codex-say-human 安装完成。"
echo "备份目录: $BACKUP_DIR"
echo "回滚命令: $ROOT_DIR/scripts/uninstall.sh"
