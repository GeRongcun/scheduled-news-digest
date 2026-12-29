# Ubuntu 服务器定时跑联播（ecs 示例）

与 Cursor 云端 Automation 二选一；凭据放仓库根目录 `.scheduled-news-digest.env`（已 gitignore），不进 Git。

## 1. 仓库

```bash
mkdir -p ~/scheduled-news-digest && cd ~/scheduled-news-digest
git clone https://github.com/GeRongcun/scheduled-news-digest.git .
git pull
```

配置 GitHub 推送（SSH deploy key 或 HTTPS + PAT）。

## 2. 环境变量

```bash
cp server.env.example .scheduled-news-digest.env
nano .scheduled-news-digest.env   # 填入 OA_* 与 CURSOR_API_KEY
chmod 600 .scheduled-news-digest.env
```

换票自测（勿把 token 贴到聊天）：

```bash
set -a && source .scheduled-news-digest.env && set +a
curl -sS -X POST "$OA_BASE/api/v1/auth/integration/token" \
  -H "Content-Type: application/json" \
  -d "{\"client_id\":\"$OA_CLIENT_ID\",\"client_secret\":\"$OA_CLIENT_SECRET\"}"
```

## 3. Python 依赖

```bash
cd ~/scheduled-news-digest
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 4. 手动试跑

默认 `SCHEDULED_NEWS_RUNTIME=cloud`：在 Cursor 云端 VM 克隆 GitHub、用 `env_vars` 注入 `OA_*`（不必 Premium Dashboard Secrets），**ECS 无需 `agent login`**。

```bash
source .venv/bin/activate
python3 run_daily.py
```

成功时应：GitHub 出现 `news/新闻联播速递_YYYYMMDD.txt` 与提交、OA 发布、终端末为三行回报。

若坚持用本机 Agent：`SCHEDULED_NEWS_RUNTIME=local`，且需 `~/.local/bin/agent` 已登录或 `agent -p --force` 能跑通。

若报 `运行失败: run_id=run-...`：

1. 在 [Cursor 仪表盘 Runs](https://cursor.com/dashboard) 搜索该 `run_id` 看失败原因。
2. **SDK 本地 Agent** 在 ECS 上通常还需安装 **Cursor CLI**（无图形界面亦可）：

```bash
curl https://cursor.com/install -fsS | bash
command -v cursor-agent || command -v cursor
```

3. Git 推送：`git config user.email` / `user.name` 已设，且 `git push` 对 `origin main` 成功。
4. 手动检查：`git status`、`ls news/` 看 Agent 是否写到一半。

若报 Agent / CLI 相关错误，确认本机可访问 Cursor API，且 `CURSOR_API_KEY` 有效。

## 5. Cron（每天 08:00 上海）

```bash
crontab -e
```

```cron
TZ=Asia/Shanghai
0 8 * * * . $HOME/scheduled-news-digest/.scheduled-news-digest.env && cd $HOME/scheduled-news-digest && $HOME/scheduled-news-digest/.venv/bin/python3 run_daily.py >> $HOME/xwlb-daily.log 2>&1
```

## 6. 其它

- Cursor 网页 Automation 请 **Inactive**，避免重复发帖。
- OA 集成说明见盐城 OA 主仓 `docs/23新闻联播AI豆包公网接入.md`。