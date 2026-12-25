# scheduled-news-digest

定时资讯纯文本归档仓（首期：中央电视台《新闻联播》速递，后续可扩展其他资讯类型）。

- 联播文本：`news/新闻联播速递_YYYYMMDD.txt`
- OA 发布由 HTTPS 接口完成；凭据不进本仓（云端 Secrets 或服务器 `~/.scheduled-news-digest.env`）。
- **ECS / Ubuntu 定时**：见 [SERVER.md](SERVER.md)，执行 `run_daily.py`。