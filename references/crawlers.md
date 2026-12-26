# 爬虫权限与平台链路（规则版本 sga-1.0.0）

> 一句话前提：**挡了爬虫，后面所有内容项全部作废。** 本文件是 `SGA-CRAWL-02`、`SGA-CRAWL-03`、`SGA-GEO-01` 的判定依据。
> 同一爬虫在国内与海外的重要性不同，因此采用**双 Tier 表**，由 `--market domestic|global|both` 决定使用哪一套。

## 一、状态取值

| 状态 | 含义 |
|---|---|
| `ALLOWED` | robots.txt 中有该 UA 的显式段且未 Disallow |
| `BLOCKED` | 该 UA 段下 `Disallow: /` |
| `PARTIALLY_BLOCKED` | 该 UA 段下有部分路径被 Disallow |
| `ALLOWED_BY_DEFAULT` | 无该 UA 段，且 `User-agent: *` 未全站禁止 |
| `BLOCKED_BY_WILDCARD` | 无该 UA 段，但 `User-agent: *` 下 `Disallow: /` |
| `NOT_MENTIONED` | robots.txt 存在，但既无该 UA 段也无 `*` 段 |
| `NO_ROBOTS_TXT` | 无 robots.txt（默认允许抓取，属可接受状态） |

> 状态是**规则检测得出**的 robots 文本结论，不等于线上 WAF 一定放行。改完 robots 后必须再用对应 UA 做一次 `curl -I` 验证。

## 二、双 Tier 爬虫表

`Tier1` = 直接决定搜索/AI 检索可见性，必须 ALLOW；`Tier2` = 覆盖主流生态，建议 ALLOW；`Tier3` = 仅训练或低价值采集，按策略决定。`0` 表示该市场下不参与判定。

| UA | 运营方 | 国内 Tier | 海外 Tier | 作用与用途 |
|---|---|---:|---:|---|
| `Googlebot` | Google | 2 | 1 | 自然搜索与 AI Overviews 检索来源 |
| `Bingbot` | 微软 | 1 | 1 | Copilot 检索底座；Kimi / DeepSeek 等无自建爬虫的国产 AI 主要走 Bing 索引 |
| `Baiduspider` | 百度 | 1 | 0 | 百度搜索索引；文心一言 / 百度 AI 搜索主来源 |
| `Sogou web spider` | 搜狗 | 1 | 0 | 腾讯元宝 / 微信搜索主索引来源 |
| `YisouSpider` | 神马（阿里） | 1 | 0 | 夸克 / UC 搜索，通义千问主要检索来源 |
| `Bytespider` | 字节跳动 | 1 | 3 | 豆包 / 字节系自建索引爬虫；国内业务必须 ALLOW |
| `360Spider` | 360 | 2 | 0 | 360 智脑 / 纳米 AI 索引来源 |
| `ToutiaoSpider` | 今日头条 | 2 | 0 | 头条内容池，间接影响豆包召回 |
| `GPTBot` | OpenAI | 2 | 1 | ChatGPT 联网浏览与检索，抓取内容可能用于训练 |
| `OAI-SearchBot` | OpenAI | 2 | 1 | 仅服务 ChatGPT 搜索，不用于训练 |
| `ChatGPT-User` | OpenAI | 2 | 1 | 用户让 ChatGPT 访问指定 URL 时触发 |
| `ClaudeBot` | Anthropic | 2 | 1 | Claude 检索与网页抓取 |
| `PerplexityBot` | Perplexity | 2 | 1 | Perplexity 实时检索，答案带来源链接 |
| `Google-Extended` | Google | 3 | 2 | 控制 Gemini 训练使用，不影响自然搜索排名与 AI Overviews 检索 |
| `GoogleOther` | Google | 3 | 2 | 研究与非排名类抓取 |
| `Applebot` / `Applebot-Extended` | Apple | 3 | 2 | Siri / Apple Intelligence |
| `Amazonbot` | Amazon | 3 | 2 | Alexa / Amazon AI |
| `FacebookBot` / `meta-externalagent` | Meta | 3 | 2 | Meta AI 抓取 |
| `DuckAssistBot` / `YouBot` | DuckDuckGo / You.com | 3 | 2 | AI 摘要与实时答案 |
| `CCBot` | Common Crawl | 3 | 3 | 公共训练语料，不做实时检索 |
| `anthropic-ai` / `cohere-ai` | Anthropic / Cohere | 3 | 3 | 模型训练采集 |

> **不要把只封 `Bytespider` 的海外模板照搬到国内站点**；只要有国内业务，这条就是自断豆包链路。
> 上表 UA 中，国内厂商的公开 UA 文档并不完整且会变更；不要把不确定的 UA 当成事实写进报告，优先用服务器日志核实（见第六节）。

## 三、平台链路映射（SGA-GEO-01）

国内多数大模型**不自建全量爬虫**，而是调用搜索引擎索引；因此判的是「底层搜索爬虫有没有被挡」，而不是模型名本身。

| 市场 | AI 入口 | 检索链路 | 关键放行对象 | 链路判定 |
|---|---|---|---|---|
| 国内 | 豆包 | 字节自建检索 | `Bytespider` | 可达 / 部分可达 / 阻断 |
| 国内 | 文心一言 / 百度 AI 搜索 | 百度索引 | `Baiduspider` | 可达 / 部分可达 / 阻断 |
| 国内 | 元宝（混元） | 搜狗 / 腾讯系索引 | `Sogou web spider` | 可达 / 部分可达 / 阻断 |
| 国内 | 通义千问 | 夸克 / 神马索引 | `YisouSpider` | 可达 / 部分可达 / 阻断 |
| 国内 | Kimi / DeepSeek | 第三方搜索服务（多为 Bing 索引） | `Bingbot` | 可达 / 部分可达 / 阻断 |
| 海外 | ChatGPT Search | OpenAI 检索 | `OAI-SearchBot` / `ChatGPT-User` | 可达 / 部分可达 / 阻断 |
| 海外 | Perplexity | 自建实时检索 | `PerplexityBot` | 可达 / 部分可达 / 阻断 |
| 海外 | Claude | Anthropic 检索 | `ClaudeBot` | 可达 / 部分可达 / 阻断 |
| 海外 | Google AI Overviews / Gemini | Google 检索 | `Googlebot` | 可达 / 部分可达 / 阻断 |
| 海外 | Copilot | Bing 索引 | `Bingbot` | 可达 / 部分可达 / 阻断 |

判定规则：所需爬虫 `BLOCKED` / `BLOCKED_BY_WILDCARD` → **阻断**；`PARTIALLY_BLOCKED` 且核心路径被挡 → **部分可达**；其余 → **可达**。任一链路判「阻断」时，`SGA-GEO-01` 为 `fail` 并排整改清单第一。

## 四、其他抓取入口

| 入口 | 判定 | 说明 |
|---|---|---|
| `/llms.txt` | 存在且格式合规 → 弱加分 | 社区提案标准；Google 已公开表示不使用，国内厂商采纳情况未经官方确认 |
| `/llms-full.txt` | 存在 → 弱加分 | 全量内容版，体积过大时不建议 |
| `/ai.txt` | 存在 → 弱加分 | 提案标准，普及度低 |
| `meta robots` | 含 `noindex` / `none` / `noai` → 高危 | `noai` 为新兴拒绝 AI 使用标记 |
| `X-Robots-Tag` | 含 `noindex` / `noai` / `noimageai` → 高危 | 响应头优先级高于 meta，且对非 HTML 资源生效 |
| `Content-Signal` | `ai-train=no, search=yes, ai-retrieval=yes` | IETF 草案，仅作偏好声明与弱加分 |
| 纯 CSR 渲染 | 首屏 HTML 无正文 → 高危 | Tier1 爬虫 JS 渲染能力有限；首要行动是 SSR/SSG/预渲染 |

## 五、推荐 robots.txt 片段（国内 + 海外双市场）

```
# ===== 搜索引擎与 AI 检索爬虫：放行 =====
User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: Baiduspider
Allow: /

User-agent: Sogou web spider
Allow: /

User-agent: YisouSpider
Allow: /

User-agent: Bytespider
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

# ===== 训练类爬虫：按策略决定 =====
User-agent: CCBot
Disallow: /

# ===== AI 使用偏好声明（IETF 草案，选填）=====
Content-Signal: ai-train=no, search=yes, ai-retrieval=yes

Sitemap: https://example.com/sitemap.xml
```

注意：不要写 `User-agent: *` + `Disallow: /`，这一句会连带封掉所有 AI 检索链路。

## 六、用服务器日志核实真实爬虫（推荐给站长）

robots.txt 只能说明「文本上允许」，真实放行还要看服务器日志：

```bash
# Nginx 近 7 天按 UA 统计访问量
awk -F'"' '{print $6}' /var/log/nginx/access.log \
  | sort | uniq -c | sort -rn | head -50

# 只看疑似 AI / 爬虫 UA
grep -iE 'bot|spider|crawl|GPT|Claude|Perplexity|Bytespider|Baiduspider|360Spider' \
  /var/log/nginx/access.log | awk -F'"' '{print $6}' | sort | uniq -c | sort -rn

# 是否被 WAF 返回 403 / 429
grep -iE 'bot|spider' /var/log/nginx/access.log | awk '$9 ~ /40[39]|429/' | head -20
```

重点看三件事：目标爬虫**有没有来过**、拿到的是 **200 还是 403/429**、UA **是否真实**（结合反向 DNS `dig -x <IP>` 核对官方域名段）。
