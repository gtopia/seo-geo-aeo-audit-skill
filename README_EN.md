<p align="right">🌐 <a href="README.md"><b>← 简体中文</b></a> · <b>English</b></p>

<div align="center">

# seo-geo-aeo-audit-skill

<p align="center">
  An Agent Skill and offline rule engine for SEO / GEO / AEO website audits<br/>
  Turning "not found, not cited, not answered" into 78 evidence-backed, actionable checks
</p>

[![skills.sh](https://skills.sh/b/gtopia/seo-geo-aeo-audit-skill)](https://skills.sh/gtopia/seo-geo-aeo-audit-skill)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Standard-green)](https://agentskills.io)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Standard%20Library%20Only-brightgreen)](#quick-start)

</div>

---

## Why this exists

Classic SEO tooling checks titles, keywords, and links. AI search asks a different set of questions: can crawlers get in, is the entity unambiguous, can a paragraph stand on its own when quoted, and does a question heading get a direct answer? Site owners receive a "score: 62" without knowing whether to fix `robots.txt`, add SSR, or rewrite answer blocks first.

This Skill combines SEO (getting found), GEO (getting understood and cited), and AEO (getting directly answered) into one audit: **78 unique `SGA-*` checks across nine categories**, evaluated in four layers: **rule-engine verification → AI semantic review → publisher/platform confirmation → prescriptions and re-audit**.

What you get:

- Per-item evidence (URL, HTTP status, response headers, source snippets, word counts, density, JSON-LD syntax position) and production-ready fix actions
- A 0–100 score with hard caps, a P0 blocking banner, and a P0 → P1 → P2 remediation order
- Full-page 1–5 gram density leaderboards, topic focus, and Top 5 / Bottom 5 citable paragraphs
- Copy-paste JSON-LD prescriptions by page type, with explicit placeholders and no fabricated facts
- Re-audit `diff` against a previous report (`fixed` / `still` / `fresh` / `unsure`)
- Honest boundaries: `unknown` means unconfirmed, `unable` means no data was obtained; neither counts as `pass` or enters the denominator

> All scores and conclusions are internal heuristics, not official search-engine or AI-platform ratings. No ranking, recommendation, citation, or traffic is guaranteed.

## Key capabilities

| Capability | Details |
|---|---|
| **78-item single source of truth** | `references/checks.md` defines 78 unique `SGA-*` IDs in nine categories; shared by the engine and reports, with a completeness gate |
| **Zero-dependency rule engine** | `scripts/audit_site.py` uses only the Python standard library; checks reachability, dual-tier crawler tables, five platform chains, robots/sitemap, TDK, headings, word count, n-gram leaderboards, links, images, JSON-LD syntax, and paragraph citability |
| **Dual-market crawler logic** | Domestic and global tier tables; most domestic LLMs query search indexes rather than crawling directly, so chain health is judged by the underlying search crawler |
| **AI evidence bundle** | `--ai-bundle` exports `mode=ai` checks, sampled text, and Top/Bottom paragraphs so the Agent judges meaning against evidence, never guesses |
| **Topic focus and word-count caps** | Focus <55% caps total at 65, <35% at 45, <15% at 25; body <600/300/100 words caps at 75/55/35 (interactive tool pages may be exempted with a stated reason) |
| **Schema prescriptions** | W3C JSON-LD 1.1 templates for homepage, article, product, service, FAQ, and local business, with `YOUR_` placeholders |
| **Re-audit diff** | `--compare previous.json` surfaces `fixed / still / fresh / unsure` so you only act on what remains broken or is new |

## Quick start

### 1. Install as an Agent Skill

Based on the open [Agent Skills](https://agentskills.io) protocol; runs in Claude Code, Codex, Cursor, Trae, WorkBuddy, Gemini CLI, Cline, OpenCode, and other compatible agents.

**Option A: Ask your agent to install it (simplest, cross-runtime)**

Open the agent you are using and send:

```text
Install this skill for me: https://github.com/gtopia/seo-geo-aeo-audit-skill
```

Or in Chinese (the exact phrase many agents recognize):

```text
帮我安装这个 skill：https://github.com/gtopia/seo-geo-aeo-audit-skill
```

The agent installs it into its own skills directory.

**Option B: `skills` CLI (recommended, targets a specific agent)**

```bash
npx skills add gtopia/seo-geo-aeo-audit-skill
```

By default it detects your current agent. To choose targets explicitly, pass `-a / --agent` (multiple values allowed, `*` for all; add `-g` for user-level and `-y` to skip prompts):

```bash
npx skills add gtopia/seo-geo-aeo-audit-skill -a claude-code
npx skills add gtopia/seo-geo-aeo-audit-skill -a codex cursor
npx skills add gtopia/seo-geo-aeo-audit-skill -a '*' -g -y
```

Common agent IDs and user-level skill paths:

| Agent | `-a` value | User-level path |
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
| Trae (Global) | `trae` | `~/.trae/skills/` |
| Trae CN | `trae-cn` | `~/.trae-cn/skills/` |
| Lingma (Tongyi Lingma) | `lingma` | `~/.lingma/skills/` |
| Qoder CN | `qoder-cn` | `~/.agents/skills/` |
| Kimi Code CLI | `kimi-code-cli` | `~/.agents/skills/` |

For Trae, distinguish the two editions: `-a trae` for Global and `-a trae-cn` for the China edition. Both use `.trae/skills/` at project level, while their user-level paths are `~/.trae/skills/` and `~/.trae-cn/skills/` respectively.

See the [supported agents list](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) for more; `--skill` is unnecessary for a single-skill repository.

**Option C: Copy into your skills directory**

```bash
# Generic user-level (available globally)
cp -R seo-geo-aeo-audit-skill ~/.agents/skills/

# Generic project-level (shared with the team)
cp -R seo-geo-aeo-audit-skill .agents/skills/

# Claude Code user-level example
cp -R seo-geo-aeo-audit-skill ~/.claude/skills/
```

Then invoke `$seo-geo-aeo-audit-skill` explicitly, or use natural language:

> $seo-geo-aeo-audit-skill Run a full SEO, GEO, and AEO audit on https://example.com.  
> $seo-geo-aeo-audit-skill Why can't AI search find my site? Check crawlers and platform chains first.  
> $seo-geo-aeo-audit-skill Check topic focus and the density leaderboard for this page around "project management software".

`description` uses narrow triggering: it activates for website audits, search visibility, AI citations, keyword focus, structured data, and remediation/re-audit, not for general programming, site building, or AdSense policy questions.

### 2. Run the rule engine directly

```bash
python3 scripts/audit_site.py --url https://example.com \
  --market both --keyword "project management software,team collaboration" \
  --output report.json \
  --markdown report.md \
  --ai-bundle bundle.json
```

Re-audit against a previous report:

```bash
python3 scripts/audit_site.py --url https://example.com \
  --compare report.json \
  --output report-v2.json \
  --markdown report-v2.md
```

60-second snapshot (no files written):

```bash
python3 scripts/audit_site.py --url https://example.com --snapshot
```

Common flags:

| Flag | Description |
|---|---|
| `--url` / `--site` | Target URL or domain; inner pages stay as the target, site root is used for gate files |
| `--market` | `domestic` / `global` / `both`; inferred from TLD and page language by default |
| `--keyword` | Target keywords, comma-separated (max 5); without it, topic checks use weak auto-extracted terms |
| `--sample-limit` | Number of sampled content pages (default 5, max 50) |
| `--timeout` | Per-request timeout in seconds (default 12) |
| `--ua` | `browser` / `bot`; one automatic fallback retry on the homepage |
| `--output` | Full 78-item JSON report path |
| `--markdown` | Technical Markdown report path |
| `--ai-bundle` | Evidence bundle for Agent semantic review |
| `--compare` | Previous report JSON for re-audit diff |
| `--snapshot` | Print a ≤15-line summary without writing files |
| `--allow-private` | Permit private addresses for local fixtures only |
| `--insecure` | Skip TLS verification for corporate MITM proxies only (off by default) |

### 3. Report structure

The JSON report contains `rules_version`, `summary` (score, caps, coverage, pillar rates, P0 blockers), `items` (78 items with `id/pillar/sev/mode/status/score/evidence/fix/effort`), `fix_list`, `context`, `paragraph_top5`, `paragraph_bottom5`, `schema_prescription`, and `diff` on re-audit. The Markdown report is sorted P0 → P1 → P2 and includes density leaderboards, paragraph Top/Bottom, a completeness gate, and scope disclaimers.

## Project layout

```text
seo-geo-aeo-audit-skill/
├── SKILL.md                          # Core operating manual
├── README.md / README_EN.md          # Bilingual documentation
├── LICENSE                           # MIT
├── CONTRIBUTING.md                   # Contribution guide
├── VERIFICATION.md                   # Verification method and observed results
├── CHANGELOG.md                      # Release notes
├── references/
│   ├── checks.md                     # 78 SGA-* checks, scoring and caps (single source of truth)
│   ├── crawlers.md                   # Dual-tier crawler tables, platform chains, robots template
│   ├── methodology.md                # Four-layer architecture, pipeline, citability, remediation
│   ├── schema-prescriptions.md       # JSON-LD templates by page type
│   ├── report-template.md            # Technical/executive templates and "three things this week"
│   ├── casebook.md                   # 8 case cards
│   ├── glossary.md                   # Glossary
│   └── usage-prompts.md              # Invocation templates
├── scripts/
│   ├── audit_site.py                 # Zero-dependency rule engine
│   └── quality_check.py              # Required files, 78-ID completeness, public-info hygiene
├── examples/
│   └── make_fixtures.py              # Generates healthy-site and blocked-site local fixtures
└── .github/workflows/ci.yml          # CI: quality check + fixture end-to-end verification
```

## Local verification

```bash
# 1. Required files, 78-ID completeness, public-info hygiene
python3 scripts/quality_check.py

# 2. Generate healthy and blocked fixture sites into /tmp
python3 examples/make_fixtures.py --out /tmp/sga-fixtures http://127.0.0.1:8766

# 3. Serve and audit
python3 -m http.server 8766 --bind 127.0.0.1 --directory /tmp/sga-fixtures/healthy-site
python3 scripts/audit_site.py --url http://127.0.0.1:8766 --allow-private \
  --keyword "project management software" --output /tmp/healthy.json --markdown /tmp/healthy.md
```

See [VERIFICATION.md](VERIFICATION.md) for observed results and known limitations.

## Scope and disclaimers

- GET requests only; no JS rendering, click/form interaction testing, or POST-only pages; content sampling defaults to 5 pages.
- On 403 / 429 / CAPTCHA / WAF challenges, the engine stops and marks `unable` — it never bypasses anti-bot protection.
- Semantic review is performed by the Agent from the evidence bundle and may vary across models; re-audit progress should be tracked on deterministic rule checks.
- Word counts, density ranges, focus thresholds, and paragraph lengths are internal heuristics, not official search-engine requirements.
- No ranking, recommendation, citation, or traffic is guaranteed; changes require crawlers to re-fetch; final visibility is decided by search engines and AI platforms.

## Contributing

Issues and PRs are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## License

[MIT](LICENSE) © 2026 Qiuchi(https://github.com/gtopia)
