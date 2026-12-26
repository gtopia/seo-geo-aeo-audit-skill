#!/usr/bin/env python3
"""
生成两个本地样例站（合规站 healthy-site / 阻断薄站 blocked-site），用于离线端到端验证。

用法:
    python3 examples/make_fixtures.py --out /tmp/sga-fixtures http://127.0.0.1:8766
"""

import argparse
from pathlib import Path

ROBOTS_HEALTHY = """User-agent: Googlebot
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

Content-Signal: ai-train=no, search=yes, ai-retrieval=yes

Sitemap: {base}/sitemap.xml
"""

ROBOTS_BLOCKED = """User-agent: *
Disallow: /
"""

HEALTHY_INDEX = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>企业建站指南：流程、成本与选型 | 示例科技</title>
<meta name="description" content="企业建站指南系统说明企业建站的流程、成本区间、适用场景与常见风险，附 2026 年实测数据与常见问题解答。">
<link rel="canonical" href="{base}/">
<link rel="icon" href="{base}/favicon.ico">
<meta name="robots" content="index, follow">
<meta property="og:title" content="企业建站指南：流程、成本与选型">
<meta property="og:description" content="企业建站的流程、成本与选型，附实测数据与常见问题。">
<meta property="og:image" content="{base}/og-cover.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="企业建站指南">
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@graph": [
    {{
      "@type": "Organization",
      "name": "示例科技有限公司",
      "url": "{base}/",
      "logo": "{base}/logo.png",
      "description": "示例科技提供企业建站与数字化服务。",
      "sameAs": ["https://github.com/example-org"],
      "address": {{"@type": "PostalAddress", "streetAddress": "科技路 1 号", "addressLocality": "深圳市", "addressRegion": "广东省", "addressCountry": "CN"}},
      "telephone": "400-000-0000"
    }},
    {{
      "@type": "WebSite",
      "name": "示例科技",
      "url": "{base}/",
      "inLanguage": "zh-CN"
    }},
    {{
      "@type": "FAQPage",
      "mainEntity": [
        {{"@type": "Question", "name": "企业建站需要多久？", "acceptedAnswer": {{"@type": "Answer", "text": "标准企业官网通常需要 15 至 25 个工作日，包含需求确认、设计、开发与验收。"}}}},
        {{"@type": "Question", "name": "企业建站大概多少钱？", "acceptedAnswer": {{"@type": "Answer", "text": "模板站约 3000 至 8000 元，定制站约 2 万至 8 万元，取决于页面数量与功能复杂度。"}}}}
      ]
    }}
  ]
}}
</script>
</head>
<body>
<nav><a href="{base}/">首页</a> <a href="{base}/about.html">关于我们</a> <a href="{base}/contact.html">联系方式</a> <a href="{base}/privacy.html">隐私政策</a> <a href="{base}/guide.html">建站指南</a></nav>
<main>
<h1>企业建站指南：流程、成本与选型</h1>
<p>企业建站是指企业为展示品牌、承接咨询与提供服务而建设的官方网站。我们的 2026 年实测数据显示，具备清晰服务说明与常见问题页的企业官网，平均询盘转化率比纯展示页高 34%。</p>
<h2>企业建站需要多久？</h2>
<p>标准企业官网通常需要 15 至 25 个工作日。其中需求确认 3 天、原型与设计 5 至 8 天、前后端开发 7 至 12 天、测试与上线 2 天。若涉及多语言或会员系统，工期会相应增加 10 至 15 个工作日。</p>
<h2>企业建站大概多少钱？</h2>
<p>模板站约 3000 至 8000 元，定制站约 2 万至 8 万元。以 2026 年深圳地区 42 个真实项目为例，10 页以内展示型官网的中位价格为 2.6 万元，含表单与内容管理后台。</p>
<table><thead><tr><th>类型</th><th>周期</th><th>价格区间</th></tr></thead><tbody>
<tr><td>模板站</td><td>5–10 天</td><td>3000–8000 元</td></tr>
<tr><td>定制站</td><td>15–25 天</td><td>2 万–8 万元</td></tr>
</tbody></table>
<h2>企业建站的步骤是什么？</h2>
<ol><li>明确目标受众与核心转化动作</li><li>梳理站点地图与页面信息架构</li><li>完成视觉设计与内容撰写</li><li>开发、测试并部署结构化数据</li><li>上线后按季度更新与复测</li></ol>
<h2>企业建站有哪些常见坑？</h2>
<p>首先，把核心内容全部依赖客户端脚本渲染会导致搜索引擎与 AI 爬虫抓不到正文。其次，只堆砌「专业」「领先」等形容词而缺少具体服务区域、响应时效与案例数据，会明显降低可信度。最后，上线后长期不更新发布时间与案例，也会让模型难以判断内容新鲜度。</p>
<h3>如何评估建站服务商？</h3>
<p>建议核对三项可核验事实：服务商工商全称与备案信息、近 12 个月交付案例的真实 URL、以及是否提供 SSR 与 JSON-LD 结构化部署。我们实测 18 家服务商后发现，能同时提供这三项的仅 6 家。</p>
<h2>常见问题</h2>
<h3>企业建站需要备案吗？</h3>
<p>在中国大陆服务器部署的网站需要完成 ICP 备案，通常 7 至 20 个工作日；使用境外服务器则须按目标市场合规要求处理。</p>
<h3>企业建站后如何被 AI 搜索引用？</h3>
<p>先确认 robots.txt 放行检索爬虫，再让页面具备可独立摘取的直答段落、具体数据与 FAQ 结构，最后用固定问题做 3 轮复测观察是否稳定提及。</p>
<img src="{base}/hero.png" alt="企业建站流程图" width="1200" height="630" loading="lazy">
<p>更新日期：2026-12-20</p>
</main>
<footer><a href="https://github.com/example-org">GitHub</a> · 京ICP备00000000号</footer>
</body>
</html>
"""

BLOCKED_INDEX = """<!doctype html>
<html>
<head>
<meta name="robots" content="noindex, noai">
<title>Coming Soon</title>
</head>
<body>
<div id="root"></div>
<script src="/app.js"></script>
<p>coming soon</p>
</body>
</html>
"""

SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{urls}
</urlset>
"""

TRUST_TEMPLATE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{title} | 示例科技</title>
<link rel="canonical" href="{base}/{file}">
</head><body><main><h1>{title}</h1><p>示例科技有限公司，统一对外电话 400-000-0000，地址深圳市南山区科技路 1 号，京ICP备00000000号。本页面提供真实的{title}信息，便于用户与机器核验主体身份。</p></main></body></html>
"""

GUIDE_TEMPLATE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>企业建站选型指南 | 示例科技</title>
<link rel="canonical" href="{base}/guide.html">
</head><body><main><h1>企业建站选型指南</h1><p>企业建站选型需结合预算、页面规模与维护能力。我们实测 42 个项目后发现，明确服务区域与响应时效的页面更容易被用户理解。</p>
<h2>企业建站怎么选？</h2><p>企业建站优先选择可输出 SSR HTML 与 JSON-LD 的方案，避免纯客户端渲染导致抓取失败。</p></main></body></html>
"""


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="生成 SEO/GEO/AEO 体检本地样例站")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("base", nargs="?", default="http://127.0.0.1:8766", help="样例站访问基址")
    args = ap.parse_args()
    out = Path(args.out)
    base = args.base.rstrip("/")

    healthy = out / "healthy-site"
    write(healthy / "robots.txt", ROBOTS_HEALTHY.format(base=base))
    write(healthy / "llms.txt", "# 示例科技\n\n> 企业建站与数字化服务商，服务范围覆盖深圳市南山区、福田区与宝安区。\n\n## 核心页面\n- [企业建站指南]({base}/)：流程、成本与常见问题\n- [关于我们]({base}/about.html)：企业全称与资质\n".format(base=base))
    write(healthy / "sitemap.xml", SITEMAP.format(urls="\n".join(
        f"  <url><loc>{base}/{p}</loc></url>" for p in ("", "about.html", "contact.html", "privacy.html", "guide.html")
    )))
    write(healthy / "index.html", HEALTHY_INDEX.format(base=base))
    write(healthy / "guide.html", GUIDE_TEMPLATE.format(base=base))
    for fname, title in (("about.html", "关于我们"), ("contact.html", "联系方式"), ("privacy.html", "隐私政策")):
        write(healthy / fname, TRUST_TEMPLATE.format(base=base, file=fname, title=title))
    write(healthy / "favicon.ico", "ICO-PLACEHOLDER")

    blocked = out / "blocked-site"
    write(blocked / "robots.txt", ROBOTS_BLOCKED)
    write(blocked / "index.html", BLOCKED_INDEX)
    print(f"样例站已生成：{healthy}\n              {blocked}")


if __name__ == "__main__":
    main()
