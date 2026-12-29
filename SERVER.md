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

不要在 crontab 里 `source` 凭据文件（secret 里的特殊字符会让整行静默失败）。包装脚本 `run_daily.sh` 只调 venv 里的 Python，由 `run_daily.py` 读 `.scheduled-news-digest.env`。

在服务器仓库根目录：

```bash
cd ~/scheduled-news-digest
git pull
chmod +x run_daily.sh install_cron.sh
./install_cron.sh
```

`install_cron.sh` 会：启动 `cron` 服务（若已停）、写入下面这条（`CRON_TZ` 保证按上海时间 08:00 触发，避免 ECS 系统时区是 UTC 时对不上）：

```cron
SHELL=/bin/bash
CRON_TZ=Asia/Shanghai
TZ=Asia/Shanghai
0 8 * * * /home/gerc/scheduled-news-digest/run_daily.sh
```

马上验证（不必等到明天 8 点）：

```bash
~/scheduled-news-digest/run_daily.sh
tail -n 80 ~/xwlb-daily.log
crontab -l
systemctl is-active cron
```

日志里应先出现 `===== ... start ... =====`，再是 `[start] runtime=...`。若日志文件根本没有新行，是 crontab / cron 服务问题，不是 Python。

排查：

| 现象 | 处理 |
|------|------|
| `crontab -l` 为空或没有 `run_daily.sh` | 再跑一次 `./install_cron.sh` |
| `systemctl is-active cron` 不是 `active` | `sudo apt-get install -y cron && sudo systemctl enable --now cron` |
| 8 点没跑、下午才跑 | 系统时区是 UTC；必须带 `CRON_TZ=Asia/Shanghai`（安装脚本已写） |
| 日志有 `缺少 CURSOR_API_KEY` | 把 Cursor API key 写入 `.scheduled-news-digest.env` |
| 日志有 `Agent 启动失败` | 看 [Cursor 仪表盘 Runs](https://cursor.com/dashboard)，确认 API key 有效、云端能拉 GitHub |

手动改 crontab：`crontab -e`。旧的一行 `source ... && python3 run_daily.py` 请删掉，避免跑两次。

## 6. 其它

- Cursor 网页 Automation 请 **Inactive**，避免重复发帖。
- OA 集成说明见盐城 OA 主仓 `docs/23新闻联播AI豆包公网接入.md`。