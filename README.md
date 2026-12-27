<p align="right">🌐 <b>简体中文</b> · <a href="README_EN.md"><b>English →</b></a></p>

<div align="center">

# seo-geo-aeo-audit-skill

<p align="center">
  面向任意网站的 SEO / GEO / AEO 三合一体检 Skill 与离线规则引擎<br/>
  把「搜不到、不被引用、答不出」拆成 78 条带证据、带修复动作的具体条目
</p>

[![skills.sh](https://skills.sh/b/gtopia/seo-geo-aeo-audit-skill)](https://skills.sh/gtopia/seo-geo-aeo-audit-skill)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Standard-green)](https://agentskills.io)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Standard%20Library%20Only-brightgreen)](#快速开始)

</div>

---

## 为什么需要它

传统 SEO 工具看 Title、关键词与外链，AI 搜索却要回答另一个问题：爬虫进不进得来、实体能不能对齐、段落能不能被独立摘走、问句有没有直答。站长拿到一份「评分 62 分」却不知道先改 `robots.txt`、先做 SSR，还是先重写段落。

本 Skill 把 SEO（被找到）、GEO（被读懂并摘走）、AEO（被直接回答）合成一次体检：**78 个唯一 `SGA-*` 检查项（九大类）**，按「规则引擎实测 → AI 语义审 → 站长/平台确认 → 处方与复测」四层判定，给出：

- 逐项证据（URL、HTTP 状态、响应头、原文片段、词量、密度、JSON-LD 语法位置）与成品级修复动作
- 总分、七项口径的封顶规则、P0 阻断提示与 P0→P1→P2 整改优先级
- 全页 1–5 词密度榜、主题聚焦度、段落可引用性 Top 5 / Bottom 5
- 按页面类型生成可直接粘贴的 JSON-LD 处方（占位符显式标注，绝不编造事实）
- 复检 `diff`：对比上次报告，区分 `fixed` / `still` / `fresh` / `unsure`
- 诚实边界：`unknown` 是待确认、`unable` 是没拿到数据，两者都不计入分母，不把留白猜成通过

> 体检分与结论均为内部口径，不代表任何搜索引擎或 AI 平台官方评分，不承诺排名、推荐、引用或流量。

## 核心能力

| 能力 | 说明 |
|---|---|
| **78 项单一事实源** | `references/checks.md` 定义九大类 78 个唯一 `SGA-*` ID，脚本与报告共用，出厂门禁校验无遗漏无重复 |
| **零依赖规则引擎** | `scripts/audit_site.py` 仅用 Python 标准库；实测首页可达性、双 Tier AI 爬虫表、五条平台链路、robots / sitemap、TDK、标题层级、词量、n-gram 密度榜、链接与图片、JSON-LD 语法与段落可引用性 |
| **双市场爬虫与链路判定** | 国内 / 海外分 Tier 表；国内多数大模型走底层搜索索引，因此判链路而非模型名；拒绝照搬只封 `Bytespider` 的海外模板 |
| **AI 证据包交接** | `--ai-bundle` 输出 `mode=ai` 项与抽样正文、Top/Bottom 段落；Agent 按证据逐项判读，证据不足不定罪 |
| **主题聚焦与词量封顶** | 聚焦度 <55% 封顶 65、<35% 封顶 45、<15% 封顶 25；正文 <600/300/100 词分别封顶 75/55/35（工具页可豁免） |
| **Schema 开方** | 按首页/文章/产品/服务/FAQ/本地服务给 W3C JSON-LD 1.1 处方，占位符显式标注 |
| **复检对比** | `--compare previous.json` 输出 `fixed/still/fresh/unsure`，只处理未修好与新增项 |

## 快速开始

### 1. 安装为 Agent Skill

本 Skill 基于开放的 [Agent Skills](https://agentskills.io) 协议，可在 Claude Code、Codex、Cursor、Trae、WorkBuddy、Gemini CLI、Cline、OpenCode 等兼容 Agent 中运行。

**方式一：直接让 Agent 安装（最省事，跨 runtime）**

打开你正在用的 Agent，把下面这句发给它：

```text
帮我安装这个 skill：https://github.com/gtopia/seo-geo-aeo-audit-skill
```

Agent 会按自身技能目录约定完成安装。

**方式二：用 `skills` CLI 安装（推荐，可精确指定 Agent）**

```bash
npx skills add gtopia/seo-geo-aeo-audit-skill
```

默认自动识别当前 Agent；需要指定目标时加 `-a / --agent` 参数（可一次传多个，`*` 表示全部；配合 `-g` 装到用户级、`-y` 免交互）：

```bash
npx skills add gtopia/seo-geo-aeo-audit-skill -a claude-code
npx skills add gtopia/seo-geo-aeo-audit-skill -a codex cursor
npx skills add gtopia/seo-geo-aeo-audit-skill -a '*' -g -y
```

常用 Agent 的 `-a` 标识与用户级技能目录：

| Agent | `-a` 参数 | 用户级技能目录 |
|---|---|---|
| Claude Code | `claude-code` | `~/.claude/skills/` |
| Codex | `codex` | `~/.agents/skills/` |
| Cursor | `cursor` | `~/.agents/skills/` |
| Gemini CLI | `gemini-cli` | `~/.agents/skills/` |
| GitHub Copilot | `github-copilot` | `~/.agents/skills/` |
| Cline | `cline` | `~/.agents/skills/` |
| Windsurf | `windsurf` | `~/.agents/skills/` |
| OpenCode | `opencode` | `~/.agents/skills/` |
| OpenClaw | `openclaw` | `~/.openclaw/skills/` |
| Trae（国际版） | `trae` | `~/.trae/skills/` |
| Trae CN（国内版） | `trae-cn` | `~/.trae-cn/skills/` |
| 通义灵码 Lingma | `lingma` | `~/.lingma/skills/` |
| Qoder CN | `qoder-cn` | `~/.agents/skills/` |
| Kimi Code CLI | `kimi-code-cli` | `~/.agents/skills/` |

Trae 用户注意区分版本：国际版用 `-a trae`，国内版用 `-a trae-cn`；两者的项目级技能目录都是 `.trae/skills/`，用户级目录则分别是 `~/.trae/skills/` 与 `~/.trae-cn/skills/`。

更多 Agent 见 [skills CLI 支持列表](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)；单 Skill 仓库无需再加 `--skill`。

**方式三：手动复制到技能目录**

把整个仓库目录复制到所用 Agent 运行时的技能目录：

```bash
# 通用用户级技能（全局可用）
cp -R seo-geo-aeo-audit-skill ~/.agents/skills/

# 或通用项目级技能（随仓库共享给团队）
cp -R seo-geo-aeo-audit-skill .agents/skills/

# Claude Code 用户级示例
cp -R seo-geo-aeo-audit-skill ~/.claude/skills/
```

之后可显式调用 `$seo-geo-aeo-audit-skill`，或直接用自然语言触发：

> $seo-geo-aeo-audit-skill 给 https://example.com 做一次完整的 SEO、GEO、AEO 体检。  
> $seo-geo-aeo-audit-skill 我的站为什么在 AI 搜索里搜不到？先查爬虫和平台链路。  
> $seo-geo-aeo-audit-skill 看看这个页面围绕「企业建站」的主题聚焦度和密度榜。

`description` 采用窄触发设计：只在网站体检、搜索可见性、AI 引用、关键词聚焦、结构化数据与整改复测场景激活，不在一般编程、建站或 AdSense 政策问题上自动触发。

### 2. 直接运行规则引擎

```bash
python3 scripts/audit_site.py --url https://example.com \
  --market both --keyword "企业建站,官网搭建" \
  --output report.json \
  --markdown report.md \
  --ai-bundle bundle.json
```

复检时对比上次结果：

```bash
python3 scripts/audit_site.py --url https://example.com \
  --compare report.json \
  --output report-v2.json \
  --markdown report-v2.md
```

只看 60 秒快照（不写文件）：

```bash
python3 scripts/audit_site.py --url https://example.com --snapshot
```

常用参数：

| 参数 | 说明 |
|---|---|
| `--url` / `--site` | 目标 URL 或域名；内页保留为目标页，站点根用于门槛文件 |
| `--market` | `domestic` / `global` / `both`，默认按 TLD 与页面语言推断 |
| `--keyword` | 目标关键词，逗号分隔，最多 5 个；未指定时主题项按自动提取词弱口径评估 |
| `--sample-limit` | 内容页抽样数量（默认 5，上限 50） |
| `--timeout` | 单次请求超时秒数（默认 12） |
| `--ua` | `browser` / `bot`；首页失败时自动换另一种 UA 复测一次 |
| `--output` | 完整 78 项报告 JSON 路径 |
| `--markdown` | 技术版 Markdown 报告路径 |
| `--ai-bundle` | 导出 `mode=ai` 项与抽样正文，供 Agent 语义判读 |
| `--compare` | 上次报告 JSON，生成复检 diff |
| `--snapshot` | 仅输出 15 行以内终端快照，不写文件 |
| `--allow-private` | 仅用于本地样例/内网自测，允许访问私有地址 |
| `--insecure` | 仅用于企业代理/MITM 环境跳过 TLS 证书校验，默认关闭 |

### 3. 报告结构

JSON 报告包含 `rules_version`、`summary`（总分、封顶、覆盖率、四维度得分率、P0 阻断）、`items`（78 项，每项含 `id/pillar/sev/mode/status/score/evidence/fix/effort`）、`fix_list`、`context`、`paragraph_top5`、`paragraph_bottom5`、`schema_prescription` 与 `diff`（复检时）。Markdown 报告按 P0 → P1 → P2 排序，附密度榜、段落 Top/Bottom、完整性门禁与口径免责。

## 项目结构

```text
seo-geo-aeo-audit-skill/
├── SKILL.md                          # 核心运行手册：运行纪律、招式、心智模型、启发式、边界
├── README.md / README_EN.md          # 中英文说明
├── LICENSE                           # MIT
├── CONTRIBUTING.md                   # 贡献指南
├── VERIFICATION.md                   # 出厂验证方法与实测摘要
├── CHANGELOG.md                      # 更新日志
├── references/
│   ├── checks.md                     # 78 项 SGA-* 清单 + 评分与封顶规则（单一事实源）
│   ├── crawlers.md                   # 双 Tier 爬虫表、平台链路映射、robots 推荐模板
│   ├── methodology.md                # 四层架构、八步流水线、段落可引用性、整改与复检
│   ├── schema-prescriptions.md       # 按页面类型的 JSON-LD 处方
│   ├── report-template.md            # 技术版/运营版报告模板与「本周三件事」
│   ├── casebook.md                   # 8 张案例卡
│   ├── glossary.md                   # 领域术语表
│   └── usage-prompts.md              # 调用模板
├── scripts/
│   ├── audit_site.py                 # 零依赖规则引擎
│   └── quality_check.py              # 必备件、78 项完整性与公开信息机检
├── examples/
│   └── make_fixtures.py              # 生成合规站 / 阻断薄站两个本地样例
└── .github/workflows/ci.yml          # CI：机检 + 样例站端到端验证
```

## 本地验证

```bash
# 1. 必备件、78 项完整性与公开信息检查
python3 scripts/quality_check.py

# 2. 生成合规站与阻断薄站样例到临时目录
python3 examples/make_fixtures.py --out /tmp/sga-fixtures http://127.0.0.1:8766

# 3. 启动静态服务并运行规则引擎
python3 -m http.server 8766 --bind 127.0.0.1 --directory /tmp/sga-fixtures/healthy-site
python3 scripts/audit_site.py --url http://127.0.0.1:8766 --allow-private \
  --keyword "企业建站" --output /tmp/healthy.json --markdown /tmp/healthy.md
```

详细验证结果与已知局限见 [VERIFICATION.md](VERIFICATION.md)。

## 边界与免责

- 只发 GET 请求，不做 JS 渲染、不测点击弹窗/表单交互、不验证 POST-only 页面；内容默认抽样 5 页。
- 遇到 403 / 429 / 验证码 / WAF 挑战时立即停手并标 `unable`，不硬刷、不绕过反爬。
- 语义判读由 Agent 按证据包完成，跨模型可能波动；复检进度以规则实测项为准。
- 词量、密度、聚焦度与段落长度阈值均为行业经验内部口径，不是搜索引擎官方门槛。
- 不保证排名、推荐、引用或流量；改完需等爬虫重新抓取；最终可见性由搜索引擎与 AI 平台决定。

## 贡献

欢迎 Issue 与 PR，请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可

[MIT](LICENSE) © 2026 秋池(https://github.com/gtopia)
