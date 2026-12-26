# SEO / GEO / AEO 体检 · 78 项检查清单（SGA-*）

> 规则版本：`sga-1.0.0`。本文件是检查项的**唯一事实源**：规则引擎解析此表，报告按此表校验完整性，任何新增/修改检查项都从这里开始。
> 分值、阈值与封顶线均为**内部体检口径**（基于公开可验证信号与行业经验），不是搜索引擎官方评分，也不预测排名、推荐或引用。

## 目录

- [判定字段说明](#判定字段说明)
- [A 抓取与索引门槛（10）](#a-抓取与索引门槛10)
- [B 元信息与 TDK（8）](#b-元信息与-tdk8)
- [C 内容结构与需求承接（10）](#c-内容结构与需求承接10)
- [D 关键词与主题聚焦（8）](#d-关键词与主题聚焦8)
- [E 链接与图片（8）](#e-链接与图片8)
- [F 结构化数据与机器可读（8）](#f-结构化数据与机器可读8)
- [G 权威性与可信度 E-E-A-T（8）](#g-权威性与可信度-e-e-a-t8)
- [H 答案抽取与问答准备度（8）](#h-答案抽取与问答准备度8)
- [I AI 搜索准备度与可引用性（10）](#i-ai-搜索准备度与可引用性10)
- [评分与封顶规则](#评分与封顶规则)

## 判定字段说明

| 字段 | 取值 | 含义 |
|---|---|---|
| 支柱 | `BASE` / `SEO` / `GEO` / `AEO` | 检查项归属的体检维度；`BASE` 为三大维度共同的底线门槛 |
| 级别 | `P0` / `P1` / `P2` | P0 = 阻断（不修则后续优化作废）；P1 = 高影响；P2 = 建议优化 |
| 方式 | `rule` / `ai` / `owner` | 规则引擎实测 / Agent 读证据包做语义判断 / 站长或平台后台确认 |
| 分值 | 整数 | 该项满分；所有可评估项的分值之和构成本次分母 |
| `status` | `pass` / `fail` / `unknown` / `unable` / `na` | 通过 / 未通过 / 待确认 / 未能检测 / 不适用。`unknown` 不计为 `pass`；`unable` 不进分母；`na` 必须写明理由 |

**完整性门禁**：完整报告必须恰好覆盖 78 个 `SGA-*` ID，一项不落、一项不重复；报告正文与 JSON 的 `items` 一一对应。

## A 抓取与索引门槛（10）

| ID | 支柱 | 级别 | 方式 | 分值 | 要求 | 实测/证据要点 | 修复动作 |
|---|---|---|---|---|---|---|---|
| SGA-CRAWL-01 | BASE | P0 | rule | 3 | 首页公开可达，HTTP 200 且非 WAF 挑战页 | 记录最终状态码、重定向链、响应耗时、HTML 体积；403/429/验证码则标 `unable` 并写明反爬原因，不硬刷 | 修复域名解析/服务器；对 WAF 放行搜索与 AI 爬虫，改完后自测 `curl -I` |
| SGA-CRAWL-02 | BASE | P0 | rule | 4 | 核心搜索爬虫放行（按市场：Googlebot、Bingbot；国内加 Baiduspider、Sogou web spider、YisouSpider） | 解析 `robots.txt`，按 UA 段查 ALLOW / BLOCKED / PARTIALLY_BLOCKED / BLOCKED_BY_WILDCARD | 移除 `User-agent: * / Disallow: /`，对核心爬虫显式 `Allow: /` |
| SGA-CRAWL-03 | BASE | P0 | rule | 4 | AI 检索爬虫放行（双 Tier 表：海外 Tier1 含 GPTBot / OAI-SearchBot / ChatGPT-User / ClaudeBot / PerplexityBot；国内 Tier1 含 Bytespider / Baiduspider / Sogou web spider / YisouSpider / Bingbot） | 按 `--market` 选择 Tier 表，逐 UA 给状态；注意区分「训练爬虫」与「实时检索爬虫」 | 放行对应市场 Tier1 爬虫；不要照搬只封 `Bytespider` 的海外模板 |
| SGA-CRAWL-04 | BASE | P0 | rule | 3 | `meta robots` 与 `X-Robots-Tag` 无 `noindex` / `none` / `noai` / `noimageai` | 检查 `<meta name="robots">` 与首页响应头，记录原始值 | 删除误配的 noindex / noai；检查 CDN 与框架模板默认值 |
| SGA-CRAWL-05 | BASE | P1 | rule | 2 | `robots.txt` 存在、语法有效并声明 Sitemap | 抓取 `/robots.txt`，解析 `User-agent` / `Disallow` / `Allow` / `Sitemap` 指令 | 在根目录发布有效 robots.txt 并附 `Sitemap:` 绝对地址 |
| SGA-CRAWL-06 | BASE | P1 | rule | 2 | `sitemap.xml` 存在、可解析且含有效 URL | 抓取 robots 指向或默认 `/sitemap.xml`，统计 URL 数与站点归属 | 生成 XML sitemap 并在 robots.txt 声明，提交至各搜索资源平台 |
| SGA-CRAWL-07 | BASE | P1 | rule | 2 | 重定向链 ≤2 跳、URL 规范、无会话参数 | 记录原始 URL→最终 URL 的跳转链与 `?sid=` 类参数 | 统一 301 到规范域名，消除多跳与参数化 URL |
| SGA-CRAWL-08 | BASE | P1 | rule | 2 | HTTPS 有效，无明文升级断链风险 | 检查协议、证书错误与 http→https 跳转 | 部署有效 TLS 证书并全站 301 到 HTTPS |
| SGA-CRAWL-09 | BASE | P1 | rule | 2 | 首屏 HTML 含可索引正文（SSR / SSG / 预渲染），非纯 CSR 空壳 | 对比原始 HTML 可见字数与页面结构；正文靠 JS 渲染时标 `fail` 并触发 SSR 首要行动 | 先做服务端渲染或静态预渲染，再谈补页脚/补 Schema |
| SGA-CRAWL-10 | BASE | P2 | rule | 2 | 具备机器可读声明：`llms.txt` / `ai.txt` / `Content-Signal`（选填弱加分） | 检查根目录文件与响应头；报告中声明「相关标准采纳情况未经平台官方确认」 | 用静态文件补 `llms.txt` 站点导航与 `Content-Signal`，不作为核心交付物 |

## B 元信息与 TDK（8）

| ID | 支柱 | 级别 | 方式 | 分值 | 要求 | 实测/证据要点 | 修复动作 |
|---|---|---|---|---|---|---|---|
| SGA-META-01 | SEO | P1 | rule | 3 | Title 存在且长度合理（中文建议 ≤30 字，英文 50–60 字符），非全站重复 | 读取 `<title>`，按中文 2 字符折算统计长度并给出原文 | 把核心主题前置到 Title，控制在建议长度内；已有流量页列入保护名单再改 |
| SGA-META-02 | SEO | P1 | rule | 2 | Meta Description 存在且长度合理（中文 ≤80 字，英文 150–160 字符） | 读取 `<meta name="description">` 与长度 | 补一句概括页面价值与差异化信息的高质量描述 |
| SGA-META-03 | SEO | P1 | rule | 2 | canonical 存在、为绝对 URL 且指向自身 | 读取 `<link rel="canonical">` 并对比最终 URL | 补自指 canonical；多参数/镜像页统一指向规范 URL |
| SGA-META-04 | SEO | P1 | rule | 2 | viewport 移动适配声明存在 | 检查 `<meta name="viewport">` 的 `width=device-width` | 在 `<head>` 补一行 viewport 标签 |
| SGA-META-05 | SEO | P2 | rule | 2 | `<html lang>` 与 charset 声明正确 | 读取 lang 与 `<meta charset>` | 补 `lang="zh-CN"` 或对应语言与 UTF-8 声明 |
| SGA-META-06 | SEO | P2 | rule | 2 | Open Graph 三件套 `og:title` / `og:description` / `og:image` 齐备 | 逐项检查 meta property 与图片地址是否绝对 | 补齐三件套，图片使用可公开访问的绝对 HTTPS URL |
| SGA-META-07 | SEO | P2 | rule | 2 | Twitter Card 或社交分享补强 | 检查 `twitter:card` 与 `twitter:title` | 补 `summary_large_image` 及对应字段 |
| SGA-META-08 | SEO | P1 | rule | 2 | Favicon 声明存在且可访问 | 检查 `<link rel="icon">` 或 `/favicon.ico` | 在根目录放置 favicon 并在 `<head>` 声明 |

## C 内容结构与需求承接（10）

| ID | 支柱 | 级别 | 方式 | 分值 | 要求 | 实测/证据要点 | 修复动作 |
|---|---|---|---|---|---|---|---|
| SGA-CONTENT-01 | SEO | P1 | rule | 3 | H1 唯一、非空且长度合理 | 统计 `<h1>` 数量与文本 | 合并多 H1 为唯一主标题，确保与页面主题一致 |
| SGA-CONTENT-02 | SEO | P1 | rule | 3 | 标题层级规范（不跳级、H2 ≥2），利于机器分段 | 解析 H1–H6 序列，记录跳级位置与各级数量 | 按逻辑重排标题层级，把核心子主题提升为 H2 |
| SGA-CONTENT-03 | SEO | P1 | rule | 3 | 正文词量达标（中文按字、英文按词；过薄触发总分封顶） | 统计去除脚本/样式/导航后的可见正文词量；英文 1200–1800 词为佳 | 扩写主题页或新增深度内容；工具/应用页需有可索引的原创说明 |
| SGA-CONTENT-04 | SEO | P1 | rule | 2 | 文本/代码比合理，正文可被抽取 | 计算可见文本字节数与 HTML 字节数之比，并检查正文标签分布 | 精简模板与内联脚本，把主要内容放进语义化正文标签 |
| SGA-CONTENT-05 | SEO | P1 | rule | 2 | 无占位内容（lorem ipsum / coming soon / 建设中 / TODO） | 全文正则匹配占位词并给原文片段 | 移除占位内容，替换为真实成品页 |
| SGA-CONTENT-06 | SEO | P1 | ai | 3 | 当页承接搜索意图：工具/服务页应在当页满足需求，而非「Try Now」式纯跳转落地页 | 检测文件上传/canvas/输入框/表单等交互信号 + 跳转式 CTA；无明确信号时仅提示不计分 | 把核心功能或决策信息放在目标页当页，减少跳转断层 |
| SGA-CONTENT-07 | SEO | P2 | ai | 2 | 有原创性与信息增量（一手数据、独有观点、非模板批量生成） | 读抽样正文，判断是否有可核验的自有数据或观点 | 补实测数据、案例拆解或方法框架，避免同义改写 |
| SGA-CONTENT-08 | SEO | P2 | ai | 2 | 语义角色多样（是什么 / 为什么 / 怎么做 / 场景 / 风险） | 按语义角色覆盖数给分 | 补齐缺失的语义角色小节，覆盖用户决策链 |
| SGA-CONTENT-09 | SEO | P2 | rule | 2 | 开篇 100 词内给出主题定义或核心结论 | 提取正文前 100 词，检查定义句式与结论句 | 在首段直接回答「这是什么 / 能解决什么」，删掉铺垫套话 |
| SGA-CONTENT-10 | SEO | P2 | ai | 2 | 抽样页模板重复度可控、无大面积薄页 | 对比抽样页标题与正文骨架相似度 | 为内页增加差异化主体内容，避免批量门页 |

## D 关键词与主题聚焦（8）

> 支持传入 1–5 个目标关键词（逗号分隔）。未提供时，引擎从 Title/H1 提取主题词做**弱口径**辅助判断，并在报告中注明「未指定目标关键词，主题项按自动提取词评估」，不把自动结果冒充用户目标。

| ID | 支柱 | 级别 | 方式 | 分值 | 要求 | 实测/证据要点 | 修复动作 |
|---|---|---|---|---|---|---|---|
| SGA-TOPIC-01 | SEO | P1 | rule | 3 | 目标关键词覆盖 Title | 完整命中 / 部分命中 / 未命中 | 把主关键词前置到 Title；品牌词按品牌口径放宽 |
| SGA-TOPIC-02 | SEO | P1 | rule | 2 | 目标关键词覆盖 Meta Description | 完整 / 部分 / 未命中 | 在描述中自然出现一次主关键词 |
| SGA-TOPIC-03 | SEO | P1 | rule | 3 | 目标关键词覆盖 H1 | 完整 / 部分 / 未命中 | 用包含主关键词的 H1 表达页面主题 |
| SGA-TOPIC-04 | SEO | P2 | rule | 2 | 目标关键词覆盖 H2/H3 与正文开头 100 词 | 分别统计小标题与首段覆盖 | 在首段与 1–2 个子标题中自然覆盖主题词 |
| SGA-TOPIC-05 | SEO | P1 | rule | 2 | URL slug 含目标关键词（英文/拼音场景） | 解析路径末段并做词面比对；中文 URL 或无关键词时标 `na` | 新建页面使用语义化短 slug，已有收录 URL 不轻易改 |
| SGA-TOPIC-06 | SEO | P1 | rule | 3 | 正文关键词密度健康，无堆砌 | 词组出现次数 ÷ 总词数；单词关键词关注 0.5%–3%（英文单语可放宽至 3%–5%），多词词组按覆盖加权 | 删除机械重复，用同义与相关概念替代 |
| SGA-TOPIC-07 | SEO | P1 | rule | 2 | 目标关键词登上全页 1–5 词密度榜前 10 | 生成 1–5 词密度榜（各取前 15），计算最佳覆盖名次 | 让页面实际高频词与目标主题一致，而不是只堆在 Title |
| SGA-TOPIC-08 | SEO | P1 | rule | 3 | 主题聚焦度触发总分封顶校验 | 聚焦度 <55% 封顶 65、<35% 封顶 45、<15% 封顶 25 | 先改内容主题，再谈结构项优化 |

## E 链接与图片（8）

| ID | 支柱 | 级别 | 方式 | 分值 | 要求 | 实测/证据要点 | 修复动作 |
|---|---|---|---|---|---|---|---|
| SGA-LINK-01 | SEO | P1 | rule | 2 | 内链数量合理，页面不是孤岛 | 统计同源内链数（去重） | 从首页/相关页新增上下文内链指向孤岛页 |
| SGA-LINK-02 | SEO | P2 | rule | 2 | 外链属性规范（nofollow / ugc / sponsored） | 统计外链数与属性使用 | 给广告/付费/UGC 链接补对应 rel 属性 |
| SGA-LINK-03 | SEO | P2 | rule | 2 | 锚文本可读，无空锚与「点击这里」类泛用词 | 统计空锚与泛用锚文本占比 | 用描述目标内容的词重写锚文本 |
| SGA-LINK-04 | SEO | P2 | rule | 2 | 新窗口外链带 `noopener` | 检查 `target="_blank"` 且缺 `noopener` 的链接 | 补 `rel="noopener noreferrer"` |
| SGA-IMG-01 | SEO | P1 | rule | 2 | 图片 Alt 覆盖率高且非空泛词 | 统计 `<img>` 总数、Alt 覆盖率与描述长度 | 为信息性图片补描述性 Alt，装饰图用 `alt=""` |
| SGA-IMG-02 | SEO | P2 | rule | 2 | 图片声明 width/height 或 aspect-ratio（CLS） | 统计缺尺寸声明的图片比例 | 补宽高或 CSS aspect-ratio 防止布局偏移 |
| SGA-IMG-03 | SEO | P2 | rule | 2 | 非首屏图片启用懒加载且体积可控 | 检查 `loading="lazy"` 与大图提示 | 为下方图片补 `loading="lazy"`，压缩并转 WebP/AVIF |
| SGA-IMG-04 | SEO | P2 | rule | 2 | 社交分享图可用（og:image 为绝对 HTTPS 且非占位） | 检查 og:image 的 URL 形态与可达性 | 补 1200×630 的绝对 URL 分享图 |

## F 结构化数据与机器可读（8）

| ID | 支柱 | 级别 | 方式 | 分值 | 要求 | 实测/证据要点 | 修复动作 |
|---|---|---|---|---|---|---|---|
| SGA-SCHEMA-01 | GEO | P1 | rule | 3 | JSON-LD 存在且语法合法（可解析为 JSON） | 提取 `<script type="application/ld+json">`，逐块解析并报语法错误位置 | 修正 JSON 语法；使用标准 JSON-LD 1.1 + schema.org 词汇 |
| SGA-SCHEMA-02 | GEO | P1 | rule | 3 | 按页面类型配置核心类型（首页 Organization/WebSite，文章 Article，产品 Product/Service，问答 FAQPage，本地服务 LocalBusiness，列表 BreadcrumbList） | 汇总 `@type`，按推断页面类型检查匹配度 | 按 `references/schema-prescriptions.md` 补对应类型，占位符显式标注 |
| SGA-SCHEMA-03 | GEO | P1 | rule | 2 | `@context` / `@type` 与核心必填字段完整，无占位符残留 | 检查 `@context` 是否为 schema.org、必填字段与 `YOUR_` / `TODO` 类占位 | 补齐 name/url/description 等必填字段，删除占位符 |
| SGA-SCHEMA-04 | GEO | P1 | rule | 2 | 实体一致：`name` / `url` / `logo` / `sameAs` 与页面可见信息一致 | 比对 JSON-LD 实体字段与 `<title>`、可见品牌名、社交链接 | 统一品牌全称、域名与社交主页，避免实体歧义 |
| SGA-SCHEMA-05 | GEO | P2 | rule | 2 | 文章类页面含具名 `author`、`datePublished`、`dateModified` | 检查对应字段与页面可见署名/日期 | 补真实作者与发布/更新时间，禁止虚构作者 |
| SGA-SCHEMA-06 | GEO | P2 | rule | 2 | 多语言站点有 hreflang 互指（单语站点标 `na`） | 检查 `<link rel="alternate" hreflang>` 与 x-default | 为每种语言补互指 hreflang 与 x-default |
| SGA-SCHEMA-07 | AEO | P1 | rule | 2 | 问答/步骤型内容有 FAQPage / HowTo 标记 | 检查 `@type` 与 `mainEntity` / `step` 结构 | 对真实可见的问答与步骤补标记，不能标记隐藏内容 |
| SGA-SCHEMA-08 | GEO | P1 | ai | 2 | Schema 与可见正文一致，无虚构评价、价格或资质 | 比对标记字段与页面可见事实 | 删除不可核验的 aggregateRating、虚假价格与资质声明 |

## G 权威性与可信度 E-E-A-T（8）

| ID | 支柱 | 级别 | 方式 | 分值 | 要求 | 实测/证据要点 | 修复动作 |
|---|---|---|---|---|---|---|---|
| SGA-AUTH-01 | GEO | P1 | rule | 2 | 信任页可发现且可访问（关于我们 / 联系方式 / 隐私政策） | 从首页与页脚发现并抓取对应 URL，记录状态码 | 补齐并链接到全站页脚，确保内容为真实信息而非模板占位 |
| SGA-AUTH-02 | GEO | P1 | ai | 2 | 具名作者与专业资质可见 | 读正文署名、作者简介与资质说明 | 补真实作者名、履历与审校信息 |
| SGA-AUTH-03 | GEO | P1 | ai | 2 | 主体透明：企业全称、地址、电话，国内站点含 ICP/公安备案 | 读页脚与关于页，按国内/海外市场核对主体信息 | 补工商全称、统一联系方式与备案号，保持跨平台一致 |
| SGA-AUTH-04 | GEO | P1 | ai | 2 | 外部权威引用与可核验来源（原始研究、标准、官方文档） | 统计正文中的具名机构、年份、文档/DOI 引用 | 用一手来源替换「研究表明」类模糊表述，附原文链接 |
| SGA-AUTH-05 | GEO | P2 | ai | 2 | 有实证支撑（一手测试、真实案例、数据图表） | 读抽样正文判断一手证据占比 | 增加自有测试数据、案例拆解与可复核口径 |
| SGA-AUTH-06 | GEO | P2 | rule | 2 | 品牌实体外链可见（社交主页 / sameAs / 官方账号） | 统计同品牌社交与官方平台链接，含 Organization.sameAs | 补官方账号互链并统一品牌描述口径 |
| SGA-AUTH-07 | GEO | P2 | rule | 2 | 内容新鲜度：有可见发布/更新日期与近期年份 | 检查可见日期文本与 `dateModified` | 标注真实发布/更新时间；大改后同步更新可见日期 |
| SGA-AUTH-08 | GEO | P1 | owner | 2 | 已接入 Google Search Console / Bing 网站管理员工具并可提供真实性能数据 | 未连接则标 `unknown`，不显示任何点击/曝光/排名指标 | 连接后可进入效果复测流程；未连接时写「未连接，本次未评估」 |

## H 答案抽取与问答准备度（8）

| ID | 支柱 | 级别 | 方式 | 分值 | 要求 | 实测/证据要点 | 修复动作 |
|---|---|---|---|---|---|---|---|
| SGA-AEO-01 | AEO | P1 | rule | 2 | 有问句式 H2/H3 标题（是什么 / 如何 / 为什么 / 多少 / 哪家） | 统计问句小标题数量与占比 | 把关键小节标题改写成用户真实问法 |
| SGA-AEO-02 | AEO | P1 | ai | 3 | 答案块：问句标题下紧接 40–60 词自包含直答段落 | 抽取问句标题后的首段，判断是否直接回答且脱离上下文可成立 | 在问句标题下第一行给出结论，再展开解释 |
| SGA-AEO-03 | AEO | P1 | rule | 2 | 定义句式（「X 是…」「X 指…」）与结论前置 | 在首段与小节首句中匹配定义模式 | 为页面核心概念补一句可直接摘取的定义 |
| SGA-AEO-04 | AEO | P2 | rule | 2 | 有序列表 / 步骤块可用于流程抽取 | 统计 `<ol>` / `<li>` 与步骤词密度 | 把流程改写成编号步骤，每步一个动作 |
| SGA-AEO-05 | AEO | P2 | rule | 2 | 对比表格 / 参数表可用于表格摘要 | 统计 `<table>` 与表头/行数 | 把参数与竞品对比整理成语义化表格 |
| SGA-AEO-06 | AEO | P1 | rule | 2 | FAQ 模块与 FAQPage 标记配套 | 检查可见问答块与 JSON-LD FAQPage 是否同时存在 | 增加 3–5 条真实客户问法，并配 FAQPage 标记 |
| SGA-AEO-07 | AEO | P2 | ai | 2 | 长尾疑问链覆盖（是什么 / 为什么 / 怎么做 / 多少钱 / 适合谁 / 有什么坑） | 按疑问类型覆盖数计分 | 按疑问链补齐缺失角度，避免只写产品卖点 |
| SGA-AEO-08 | AEO | P2 | owner | 2 | 精选摘要与语音回答的实际表现 | 需 GSC / 实测数据；无数据标 `unknown` | 接入平台数据后按查询逐条观察，不凭空断言 |

## I AI 搜索准备度与可引用性（10）

| ID | 支柱 | 级别 | 方式 | 分值 | 要求 | 实测/证据要点 | 修复动作 |
|---|---|---|---|---|---|---|---|
| SGA-GEO-01 | GEO | P0 | rule | 3 | 平台链路可达：按市场判定 5 条 AI 检索链路为可达 / 部分可达 / 阻断 | 依据 `references/crawlers.md` 映射底层搜索与 AI 爬虫；任一条阻断则排整改最前 | 先修链路阻断（robots / meta / WAF / SSR），其余 77 项先不动 |
| SGA-GEO-02 | GEO | P1 | rule | 3 | 段落可引用性均值达标，并给出 Top 5 / Bottom 5 段落 | 五维启发式评分（答案块 30% / 自包含 25% / 结构 20% / 数据 15% / 独特性 10%） | 优先重写 Bottom 5 段落，参照 Top 5 的句式 |
| SGA-GEO-03 | GEO | P1 | rule | 3 | 答案块质量（定义句、答案在前 60 字、问句标题、句长适中） | 段落级判别并给命中段落序号 | 把结论前置、拆长句、给小标题补问法 |
| SGA-GEO-04 | GEO | P1 | rule | 2 | 段落自包含性（理想 150–300 中文字、低代词密度、含专有名词） | 统计段落字数、代词密度与专名命中 | 补主语与专名，拆分超长段落，避免「它/这个」开头 |
| SGA-GEO-05 | GEO | P1 | ai | 3 | 事实密度高：具体数字、百分比、年份、命名来源 | 每千字统计可核验数据点与具名来源 | 用具体数值和出处替换空泛形容词 |
| SGA-GEO-06 | GEO | P1 | ai | 2 | 独特性信号：原创框架、一手数据、独有观点 | 读抽样正文判断是否有别处得不到的信息 | 发布自有结论、实验或方法论，不写通用百科复述 |
| SGA-GEO-07 | GEO | P2 | rule | 2 | 抽样页主题聚焦度稳定，无跨页方向漂移 | 对抽样页计算聚焦度均值与波动 | 统一栏目主题边界，修订偏离定位的页面 |
| SGA-GEO-08 | GEO | P2 | ai | 2 | 实体清晰、跨平台口径一致（品牌名/NAP/服务范围） | 比对官网与外部平台描述（外部平台需用户提供或公开可查） | 统一官网、地图、公众号与百科中的主体口径 |
| SGA-GEO-09 | GEO | P1 | owner | 2 | 指定查询的真实模型提及/引用观察 | 同一问题问 3 轮，三轮都命中才算稳定；未实测标 `unknown`，只写「有限实测」 | 提供 3–5 个真实用户问法做复测；一次回答不等于稳定排名 |
| SGA-GEO-10 | GEO | P2 | owner | 2 | 竞品对标与业务效果数据（SERP / 平台后台） | 未连接 GSC / Bing WMT 或未给查询记录时标 `unknown` | 导入查询记录或平台数据后进入效果复测，不做分数跨版本对比 |

## 评分与封顶规则

```
维度得分 = Σ 该项 score（pass 得满分、fail 得 0、unknown/unable/na 不计）
维度满分 = Σ 该项 max（仅统计已评估项，即 pass/fail 项）
总分 = Σ 维度得分 / Σ 维度满分 × 100，保留一位小数
```

- **分母扣除**：`unknown`（语义待判/站长待确认）与 `unable`（抓取失败/反爬拦截）都不进分母，报告中显式写明「本次评估 N/78 项，覆盖率 X%」。覆盖率 <50% 时等级带 `*` 并标注「仅供参考」。
- **P0 阻断优先**：任一 P0 项 `fail` 时，报告顶部出现红色阻断提示，不论总分多高都不给「优秀/良好」结论；`SGA-GEO-01` 平台链路阻断排在整改清单最前。
- **主题聚焦封顶**：聚焦度 <55% 总分封顶 65；<35% 封顶 45；<15% 封顶 25（仅当用户提供目标关键词且聚焦度可计算时生效）。
- **正文词量封顶**：内容页正文 <600 词封顶 75、<300 词封顶 55、<100 词封顶 35；有当页交互功能且提供原创说明的工具页可豁免，需在报告中注明豁免理由。
- **评级**：≥90 优秀 · 80–89.9 良好 · 60–79.9 及格 · <60 待整改。
- **禁止补分**：不因「行业普遍如此」或「页面看起来还行」给基准分；无证据即 `unknown` / `unable`。
- **不可跨版本比较**：规则版本写入每份报告头部；版本不同的两次诊断只做逐项对比，不做总分对比。
