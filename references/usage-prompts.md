# 调用模板

## 自然语言触发

```text
给 https://example.com 做一次完整的 SEO、GEO、AEO 体检，出报告和整改清单。
```

```text
帮我看看 example.com 为什么在 AI 搜索里搜不到，先查爬虫和平台链路。
```

```text
这个页面 https://example.com/blog/xxx 围绕「企业建站」做，帮我算主题聚焦度和全页密度榜。
```

```text
只做 60 秒快照：example.com 最要紧的三个问题是什么？
```

```text
上次报告是 report.json，我改完 robots.txt 和 Title 了，复检对比一下哪些修好了。
```

## 命令行调用

```bash
# 完整体检（国内 + 海外，指定主关键词）
python3 scripts/audit_site.py --url https://example.com \
  --market both --keyword "企业建站,官网搭建" \
  --output report.json --markdown report.md --ai-bundle bundle.json

# 复检对比
python3 scripts/audit_site.py --url https://example.com \
  --compare report.json --output report-v2.json --markdown report-v2.md

# 仅 60 秒快照（不写文件）
python3 scripts/audit_site.py --url https://example.com --snapshot

# 本地样例验证
python3 examples/make_fixtures.py --out /tmp/sga-fixtures http://127.0.0.1:8766
python3 -m http.server 8766 --bind 127.0.0.1 --directory /tmp/sga-fixtures/healthy-site
python3 -m http.server 8767 --bind 127.0.0.1 --directory /tmp/sga-fixtures/blocked-site
python3 scripts/audit_site.py --url http://127.0.0.1:8766 --allow-private \
  --output /tmp/healthy.json --markdown /tmp/healthy.md
python3 scripts/audit_site.py --url http://127.0.0.1:8767 --allow-private \
  --output /tmp/blocked.json --markdown /tmp/blocked.md
```

## 参数速查

| 参数 | 说明 |
|---|---|
| `--url` / `--site` | 目标 URL 或域名；内页输入会保留为该页，站点根用于门槛文件 |
| `--market` | `domestic` / `global` / `both`，默认按 TLD 与页面语言推断 |
| `--keyword` | 目标关键词，逗号分隔，最多 5 个；未指定时主题项按自动提取词弱口径评估 |
| `--sample-limit` | 内容页抽样数量，默认 5，上限 50 |
| `--timeout` | 单次请求超时秒数，默认 12 |
| `--output` | 完整 78 项报告 JSON |
| `--markdown` | 技术版 Markdown 报告 |
| `--ai-bundle` | 导出 `mode=ai` 项与抽样正文，供 Agent 语义判读 |
| `--compare` | 上次报告 JSON，生成复检 diff |
| `--snapshot` | 仅输出 15 行以内的终端快照，不写文件 |
| `--allow-private` | 仅用于本地样例/内网自测，允许访问私有地址 |
