#!/usr/bin/env python3
"""ECS 定时入口：用 Cursor SDK 本地 Agent 执行 .cursor-automation-prompt.txt 规范。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
PROMPT_SHORT = REPO_ROOT / ".cursor-automation-instructions-short.txt"
PROMPT_FULL = REPO_ROOT / ".cursor-automation-prompt.txt"
REPO_ENV_FILE = REPO_ROOT / ".scheduled-news-digest.env"
HOME_ENV_FILE = Path.home() / ".scheduled-news-digest.env"
# 短指令未提交仓库时仍可跑（依赖 PROMPT_FULL）
DEFAULT_AGENT_PROMPT = (
    "你是每日自动化任务执行器。本任务唯一规范来源为本仓库根目录 .cursor-automation-prompt.txt。"
    "先用 Read 读取该文件全文，再逐条严格执行（日期默认昨天、用户点名则用该日；"
    "day/YYYYMMDD.shtml 拉原始 HTML 清单；contentinfo 取正文；纯文本版式；"
    "写入 news/ 并 git 提交、OA HTTPS 三步、三行回报）。不得偏离文件；"
    "不得输出 client_secret、token 或 OA 密钥。"
)


def resolve_prompt() -> str:
    if PROMPT_SHORT.is_file():
        return PROMPT_SHORT.read_text(encoding="utf-8").strip()
    if PROMPT_FULL.is_file():
        return DEFAULT_AGENT_PROMPT.strip()
    return ""


def log(msg: str) -> None:
    print(msg, flush=True)


def stream_run(run) -> None:
    """边跑边打印阶段，不打印工具参数（避免带出密钥）。"""
    for message in run.messages():
        kind = getattr(message, "type", None)
        if kind is None and isinstance(message, dict):
            kind = message.get("type")
        if kind == "status":
            status = getattr(message, "status", "")
            detail = getattr(message, "message", "") or ""
            log(f"[status] {status} {detail}".rstrip())
        elif kind == "tool_call":
            name = getattr(message, "name", "?")
            status = getattr(message, "status", "")
            log(f"[tool] {name} {status}".rstrip())
        elif kind == "task":
            status = getattr(message, "status", "")
            text = (getattr(message, "text", "") or "").strip().replace("\n", " ")
            if len(text) > 120:
                text = text[:120] + "…"
            log(f"[task] {status} {text}".rstrip())
        elif kind == "assistant":
            content = getattr(getattr(message, "message", None), "content", ()) or ()
            for block in content:
                if getattr(block, "type", None) != "text":
                    continue
                text = (getattr(block, "text", "") or "").strip()
                if not text:
                    continue
                one_line = text.replace("\n", " ")
                if len(one_line) > 160:
                    one_line = one_line[:160] + "…"
                log(f"[assistant] {one_line}")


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
    # 项目目录优先，家目录仅作兼容后备；已在环境中的变量不覆盖
    load_env_file(REPO_ENV_FILE)
    load_env_file(REPO_ROOT / ".env")
    load_env_file(HOME_ENV_FILE)

    api_key = (os.environ.get("CURSOR_API_KEY") or "").strip()
    if not api_key:
        print("缺少 CURSOR_API_KEY（写入项目目录 .scheduled-news-digest.env）", file=sys.stderr)
        return 1
    for name in ("OA_BASE", "OA_CLIENT_ID", "OA_CLIENT_SECRET"):
        if not (os.environ.get(name) or "").strip():
            print(f"缺少 {name}（写入项目目录 .scheduled-news-digest.env）", file=sys.stderr)
            return 1

    prompt = resolve_prompt()
    if not prompt:
        print(
            f"缺少 {PROMPT_SHORT.name} 或 {PROMPT_FULL.name}",
            file=sys.stderr,
        )
        return 1
    model = (os.environ.get("CURSOR_MODEL") or "composer-2.5").strip()
    runtime = (os.environ.get("SCHEDULED_NEWS_RUNTIME") or "cloud").strip().lower()
    repo_url = (
        os.environ.get("SCHEDULED_NEWS_REPO_URL")
        or "https://github.com/GeRongcun/scheduled-news-digest"
    ).strip()
    repo_ref = (os.environ.get("SCHEDULED_NEWS_REPO_REF") or "main").strip()

    try:
        from cursor_sdk import (
            Agent,
            AgentOptions,
            CloudAgentOptions,
            CloudRepository,
            CursorAgentError,
            LocalAgentOptions,
        )
    except ImportError:
        print("请先安装依赖: pip3 install -r requirements.txt", file=sys.stderr)
        return 1

    oa_env = {
        "OA_BASE": os.environ["OA_BASE"],
        "OA_CLIENT_ID": os.environ["OA_CLIENT_ID"],
        "OA_CLIENT_SECRET": os.environ["OA_CLIENT_SECRET"],
    }

    if runtime == "local":
        agent_options = AgentOptions(
            api_key=api_key,
            model=model,
            local=LocalAgentOptions(cwd=str(REPO_ROOT)),
        )
    else:
        agent_options = AgentOptions(
            api_key=api_key,
            model=model,
            cloud=CloudAgentOptions(
                repos=[
                    CloudRepository(url=repo_url, starting_ref=repo_ref),
                ],
                env_vars=oa_env,
            ),
        )

    log(f"[start] runtime={runtime} model={model}")
    if runtime != "local":
        log(f"[start] repo={repo_url} ref={repo_ref}")
    log("[start] 正在创建 Agent，云端拉仓后才会开始抓联播，这一步可能要几分钟")

    try:
        with Agent.create(
            api_key=api_key,
            model=model,
            local=agent_options.local,
            cloud=agent_options.cloud,
        ) as agent:
            run = agent.send(prompt)
            rid = getattr(run, "id", "") or ""
            if rid:
                log(f"[start] run_id={rid}")
            stream_run(run)
            result = run.wait()
    except CursorAgentError as err:
        print(f"Agent 启动失败: {err.message}", file=sys.stderr, flush=True)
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