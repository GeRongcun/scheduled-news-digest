# scheduled-news-digest

定时资讯纯文本归档仓（首期：中央电视台《新闻联播》速递，后续可扩展其他资讯类型）。

- 联播文本：`news/新闻联播速递_YYYYMMDD.txt`
- OA 发布由 HTTPS 接口完成；凭据不进本仓（仓库根目录 `.scheduled-news-digest.env`，已 gitignore；云端可用 Secrets）。
- **ECS / Ubuntu 定时**：见 [SERVER.md](SERVER.md)，服务器上 `./install_cron.sh`（每天 08:00 上海，入口 `run_daily.sh`）。