#!/usr/bin/env bash
# Cron / 手动入口：不在 shell 里 source 凭据文件（特殊字符会让 cron 静默失败）。
# Python 会自行读取仓库 .scheduled-news-digest.env。
set -u
export TZ="${TZ:-Asia/Shanghai}"
export LANG="${LANG:-C.UTF-8}"

REPO="$(cd "$(dirname "$0")" && pwd)"
LOG="${XWLB_LOG:-$HOME/xwlb-daily.log}"
LOCK="${XWLB_LOCK:-$HOME/xwlb-daily.lock}"
PY="$REPO/.venv/bin/python3"
ENV_FILE="$REPO/.scheduled-news-digest.env"

mkdir -p "$(dirname "$LOG")" 2>/dev/null || true
touch "$LOG" 2>/dev/null || LOG="/tmp/xwlb-daily.log"

if [[ -t 1 ]]; then
  echo "已开始跑联播，终端不再刷输出。"
  echo "日志: $LOG"
  echo "云端拉仓可能要几分钟。另开一个 SSH 窗口看进度:"
  echo "  tail -f $LOG"
fi

if command -v flock >/dev/null 2>&1; then
  exec 9>"$LOCK"
  if ! flock -n 9; then
    echo "$(date '+%F %T %Z') skip: already running" >>"$LOG"
    exit 0
  fi
fi

{
  echo "===== $(date '+%F %T %Z') start pid=$$ repo=$REPO ====="
  echo "whoami=$(whoami) home=$HOME pwd=$PWD cron_tz=$TZ"

  if [[ ! -x "$PY" ]]; then
    echo "ERROR: 缺少 $PY ，先 python3 -m venv .venv && pip install -r requirements.txt"
    exit 1
  fi
  if [[ ! -f "$ENV_FILE" && ! -f "$HOME/.scheduled-news-digest.env" ]]; then
    echo "ERROR: 缺少 $ENV_FILE"
    exit 1
  fi
  if [[ ! -f "$REPO/.cursor-automation-prompt.txt" ]]; then
    echo "ERROR: 仓库不完整，缺少 .cursor-automation-prompt.txt（先 git pull）"
    exit 1
  fi

  cd "$REPO" || exit 1
  set +e
  "$PY" "$REPO/run_daily.py"
  rc=$?
  set -e
  echo "===== $(date '+%F %T %Z') end exit=$rc ====="
  exit "$rc"
} >>"$LOG" 2>&1
