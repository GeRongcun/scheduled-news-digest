#!/usr/bin/env python3
"""ECS 定时入口：用 Cursor SDK 本地 Agent 执行 .cursor-automation-prompt.txt 规范。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
PROMPT_SHORT = REPO_ROOT / ".cursor-automation-instructions-short.txt"
DEFAULT_ENV_FILE = Path.home() / ".scheduled-news-digest.env"


def load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def main() -> int:
    load_env_file(DEFAULT_ENV_FILE)
    load_env_file(REPO_ROOT / ".env")

    api_key = (os.environ.get("CURSOR_API_KEY") or "").strip()
    if not api_key:
        print("缺少 CURSOR_API_KEY（写入 ~/.scheduled-news-digest.env）", file=sys.stderr)
        return 1
    for name in ("OA_BASE", "OA_CLIENT_ID", "OA_CLIENT_SECRET"):
        if not (os.environ.get(name) or "").strip():
            print(f"缺少 {name}（~/.scheduled-news-digest.env）", file=sys.stderr)
            return 1

    if not PROMPT_SHORT.is_file():
        print(f"缺少 {PROMPT_SHORT}", file=sys.stderr)
        return 1
    prompt = PROMPT_SHORT.read_text(encoding="utf-8").strip()
    model = (os.environ.get("CURSOR_MODEL") or "composer-2.5").strip()

    try:
        from cursor_sdk import Agent, AgentOptions, CursorAgentError, LocalAgentOptions
    except ImportError:
        print("请先安装依赖: pip3 install -r requirements.txt", file=sys.stderr)
        return 1

    try:
        result = Agent.prompt(
            prompt,
            AgentOptions(
                api_key=api_key,
                model=model,
                local=LocalAgentOptions(cwd=str(REPO_ROOT)),
            ),
        )
    except CursorAgentError as err:
        print(f"Agent 启动失败: {err.message}", file=sys.stderr)
        return 1

    if result.status == "error":
        print(f"运行失败: run_id={getattr(result, 'id', '?')}", file=sys.stderr)
        return 2

    text = (result.result or "").strip()
    if text:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())