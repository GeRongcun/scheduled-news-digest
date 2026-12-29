#!/usr/bin/env bash
# 安装 / 覆盖「每天 07:00 上海」crontab，并检查 cron 服务。
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
WRAPPER="$REPO/run_daily.sh"
chmod +x "$WRAPPER" "$0" 2>/dev/null || chmod +x "$WRAPPER"

if ! command -v crontab >/dev/null 2>&1; then
  echo "ERROR: 没有 crontab 命令。Ubuntu 请先: sudo apt-get update && sudo apt-get install -y cron"
  exit 1
fi

CRON_SVC=""
if command -v systemctl >/dev/null 2>&1; then
  if systemctl list-unit-files cron.service >/dev/null 2>&1; then
    CRON_SVC=cron
  elif systemctl list-unit-files crond.service >/dev/null 2>&1; then
    CRON_SVC=crond
  fi
fi
if [[ -n "$CRON_SVC" ]]; then
  if ! systemctl is-active --quiet "$CRON_SVC"; then
    echo "cron 服务未在运行，尝试: sudo systemctl enable --now $CRON_SVC"
    if command -v sudo >/dev/null 2>&1; then
      sudo systemctl enable --now "$CRON_SVC" || true
    fi
  fi
  echo "cron 服务: $(systemctl is-active "$CRON_SVC" 2>/dev/null || echo unknown)"
fi

MARKER="# scheduled-news-digest daily"
BLOCK="${MARKER}
SHELL=/bin/bash
CRON_TZ=Asia/Shanghai
TZ=Asia/Shanghai
0 7 * * * ${WRAPPER}"

TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT
# 去掉本任务旧行，保留用户其它 crontab
crontab -l 2>/dev/null | grep -vE 'scheduled-news-digest|xwlb-daily|run_daily\.sh|run_daily\.py' >"$TMP" || true
if [[ -s "$TMP" ]]; then
  printf '%s\n\n%s\n' "$(cat "$TMP")" "$BLOCK" | crontab -
else
  printf '%s\n' "$BLOCK" | crontab -
fi

echo "已写入 crontab（每天 07:00 Asia/Shanghai → $WRAPPER）："
echo "-----"
crontab -l
echo "-----"
echo "系统时间: $(date)"
if command -v timedatectl >/dev/null 2>&1; then
  timedatectl | sed -n '1,6p'
fi
echo
echo "马上试跑（写入 \$HOME/xwlb-daily.log）:"
echo "  $WRAPPER"
echo "看日志:"
echo "  tail -n 80 \$HOME/xwlb-daily.log"
