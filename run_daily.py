#!/usr/bin/env python3
"""ECS 定时入口：用 Cursor SDK 本地 Agent 执行 .cursor-automation-prompt.txt 规范。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
PROMPT_SHORT = REPO_ROOT / ".cursor-automation-instructions-short.txt"
PROMPT_FULL = REPO_ROOT / ".cursor-automation-prompt.txt"
DEFAULT_ENV_FILE = Path.home() / ".scheduled-news-digest.env"
# 短指令未提交仓库时仍可跑（依赖 PROMPT_FULL）
DEFAULT_AGENT_PROMPT = (
    "你是每日自动化任务执行器。本任务唯一规范来源为本仓库根目录 .cursor-automation-prompt.txt。"
    "先用 Read 读取该文件全文，再逐条严格执行（上海时区算昨天、央视抓取、纯文本版式、"
    "写入 news/ 并 git 提交、OA HTTPS 三步、三行回报）。不得偏离文件；"
    "不得输出 client_secret、token 或 OA 密钥。"
)


def resolve_prompt() -> str:
    if PROMPT_SHORT.is_file():
        return PROMPT_SHORT.read_text(encoding="utf-8").strip()
    if PROMPT_FULL.is_file():
        return DEFAULT_AGENT_PROMPT.strip()
    return ""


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

    prompt = resolve_prompt()
    if not prompt:
        print(
            f"缺少 {PROMPT_SHORT.name} 或 {PROMPT_FULL.name}",
            file=sys.stderr,
        )
        return 1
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
        rid = getattr(result, "id", "?")
        tail = (getattr(result, "result", None) or "").strip()
        if tail:
            print(tail, file=sys.stderr)
        print(
            f"运行失败: run_id={rid}（在 Cursor 仪表盘 Runs 搜此 ID；"
            f"无头 Linux 需安装 Cursor CLI，见 SERVER.md）",
            file=sys.stderr,
        )
        return 2

    text = (result.result or "").strip()
    if text:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())