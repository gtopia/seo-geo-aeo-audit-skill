# 术语表

## 核心术语

| 术语 | 含义 |
|---|---|
| `SGA-*` | 本 skill 的 78 个检查项 ID，前缀按九大类分组（CRAWL / META / CONTENT / TOPIC / LINK / SCHEMA / AUTH / AEO / GEO） |
| SEO | Search Engine Optimization，面向传统搜索引擎的收录、相关性、结构与体验优化 |
| GEO | Generative Engine Optimization，面向 AI 生成式搜索的可理解、可核验、可引用优化 |
| AEO | Answer Engine Optimization，面向精选摘要、问答框与语音回答的直答结构优化 |
| `P0 / P1 / P2` | 严重级别：阻断 / 高影响 / 建议优化 |
| `rule / ai / owner` | 判定方式：规则引擎实测 / Agent 读证据包语义判断 / 站长或平台后台确认 |
| `pass / fail / unknown / unable / na` | 检查项状态；`unknown` 是待确认、`unable` 是没拿到数据，都不算 `pass` |
| Tier1 爬虫 | 直接决定搜索或 AI 检索可见性的 User-Agent，按市场分表，必须放行 |
| 平台链路 | AI 产品到官网内容之间的检索依赖路径；国内多数链路依赖底层搜索引擎索引 |
| 当页承接 | 目标页本身满足搜索意图，而非仅把用户跳转到另一个页面才满足 |
| 主题聚焦度 | Title / H1 / 正文密度 / 密度榜共同反映的页面主题集中度，不足时触发总分封顶 |
| n-gram 密度榜 | 全页可见文本按 1–5 词（中文按字串）统计的高频词组排名，用于看页面实际强调什么 |
| 段落可引用性 | 段落脱离上下文独立成立、含直答与可核验事实的程度，是准备度信号而非真实引用率 |
| 保护名单 | 已有搜索流量的页面清单，其 Title / Description / H1 原样保留，整改以加法为主 |
| 规则版本 | 报告头部的 `sga-1.0.0` 标识；不同版本不做总分对比，只做逐项对比 |
| 完整性门禁 | 校验报告恰好覆盖 78 个 `SGA-*` ID，无遗漏无重复 |

## 常见缩写

| 缩写 | 含义与本 skill 中的用法 |
|---|---|
| `JSON-LD` | JavaScript Object Notation for Linked Data，W3C 推荐的链接数据格式；以 `<script type="application/ld+json">` 嵌入 HTML，用 schema.org 词汇声明实体与事实（`Organization` / `Article` / `FAQPage` 等）。`SGA-SCHEMA-*` 检查其存在性、语法、必填字段与占位符残留 |
| `TDK` | Title / Description / Keywords，页面三项元信息；`<title>` 为搜索结果标题，`<meta name="description">` 为摘要，`<meta name="keywords">` 主流搜索引擎已基本忽略。B 类「元信息与 TDK」检查长度、唯一性与主题一致性，已有流量页面以加法整改为主 |
| `TLD` | Top-Level Domain，顶级域名后缀（`.com` / `.cn` / `.org` 等），分 gTLD（通用）与 ccTLD（国家/地区代码）；与页面 `<html lang>` 一起用于默认推断 `--market`（国内 / 海外） |
| `Tier` | 爬虫分级（`Tier1 / Tier2 / Tier3`）：Tier1 直接决定搜索或 AI 检索可见性，必须 ALLOW；Tier2 覆盖主流生态，建议 ALLOW；Tier3 仅训练或低价值采集，按策略决定。国内、海外分表，并区分「训练爬虫」与「实时检索爬虫」 |
| `UA` | User-Agent，客户端标识字符串；robots.txt 与访问日志按 UA 识别搜索引擎与 AI 爬虫 |
| `SSR / SSG / CSR` | 服务端渲染 / 静态站点生成 / 客户端渲染；纯 CSR 首屏 HTML 常无正文，Tier1 爬虫 JS 渲染能力有限，需 SSR / SSG / 预渲染 |
| `GSC / Bing WMT` | Google Search Console / Bing Webmaster Tools，官方站长平台；用于核实收录、抓取与查询表现，未接入时相关项保持 `unknown` |
| `WAF` | Web Application Firewall，网站应用防火墙；遇 403 / 429 / 验证码 / WAF 挑战时停手并标 `unable`，不硬刷、不绕过 |
| `OG` | Open Graph，社交分享元标签协议（`og:title` / `og:description` / `og:image` 等） |
| `NAP` | Name / Address / Phone，本地商户的名称、地址、电话；本地服务结构化数据须与页面可见信息一致 |
| `canonical` | 规范链接 `<link rel="canonical">`，声明页面首选 URL，用于收敛重复内容 |
| `HTTP / HTTPS` | 超文本传输协议及其 TLS 加密版本；本 skill 仅发 GET 请求，默认校验 TLS 证书 |
