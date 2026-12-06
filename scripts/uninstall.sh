#!/usr/bin/env bash
set -euo pipefail

CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
LOCAL_BIN="${USE_CODEX_BIN_DIR:-$HOME/.local/bin}"

rm -f "$CODEX_HOME/worker.config.toml" \
      "$CODEX_HOME/worker-fast.config.toml" \
      "$CODEX_HOME/worker-heavy.config.toml" \
      "$CODEX_HOME/hooks/stop-guard.py" \
      "$CODEX_HOME/hooks.json" \
      "$LOCAL_BIN/use-codex"
rm -rf "$CODEX_HOME/skills/worker-discipline"

BACKUP_DIR="$CODEX_HOME/backups/use-codex-original"
if [ ! -d "$BACKUP_DIR" ]; then
  BACKUP_DIR="$(ls -d "$CODEX_HOME/backups"/use-codex-* 2>/dev/null | sort | head -n 1 || true)"
fi

if [ -n "$BACKUP_DIR" ] && [ -d "$BACKUP_DIR" ]; then
  if [ -f "$BACKUP_DIR/AGENTS.md" ]; then
    cp -p "$BACKUP_DIR/AGENTS.md" "$CODEX_HOME/AGENTS.md"
    echo "[restore] Restored $CODEX_HOME/AGENTS.md from $BACKUP_DIR"
  fi
  if [ -f "$BACKUP_DIR/hooks.json" ]; then
    cp -p "$BACKUP_DIR/hooks.json" "$CODEX_HOME/hooks.json"
    echo "[restore] Restored $CODEX_HOME/hooks.json from $BACKUP_DIR"
  fi
else
  echo "[warn] 未找到备份目录，已移除 codex-say-human 新增文件，未改动 AGENTS.md。"
fi

echo "卸载与回滚完成。"
