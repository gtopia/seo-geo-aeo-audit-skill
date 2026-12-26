#!/usr/bin/env python3
"""
机检 seo-geo-aeo-audit-skill 的必备件、78 项唯一 ID 完整性与开源信息 hygiene。

用法:
    python3 scripts/quality_check.py [skill目录]

输出 ✓ / ! / ✗ 与原因；有 ✗ 时退出码为 1。
机检查的是「有没有与是否自洽」，好不好由 VERIFICATION.md 的端到端验证回答。
"""

import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

OK, WARN, BAD = "✓", "!", "✗"
ROOT = Path(__file__).resolve().parent.parent
if len(sys.argv) > 1:
    ROOT = Path(sys.argv[1]).resolve()

REQUIRED = [
    "SKILL.md", "README.md", "README_EN.md", "LICENSE", ".gitignore",
    "CONTRIBUTING.md", "CHANGELOG.md", "VERIFICATION.md",
    ".github/workflows/ci.yml",
    "references/checks.md", "references/crawlers.md", "references/methodology.md",
    "references/schema-prescriptions.md", "references/report-template.md",
    "references/casebook.md", "references/glossary.md", "references/usage-prompts.md",
    "scripts/audit_site.py", "scripts/quality_check.py", "examples/make_fixtures.py",
]

issues = {"bad": 0, "warn": 0}


def report(mark, msg):
    if mark == BAD:
        issues["bad"] += 1
    elif mark == WARN:
        issues["warn"] += 1
    print(f"{mark} {msg}")


def split_frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not m:
        return {}, text
    fm, body = m.group(1), text[m.end():]
    data, key = {}, None
    for line in fm.split("\n"):
        km = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if km and not line.startswith(" "):
            key = km.group(1)
            val = km.group(2).strip()
            data[key] = "" if val in ("|", ">", "|-", ">-") else val.strip("\"'")
        elif key and line.startswith(" "):
            data[key] = (data[key] + " " + line.strip()).strip()
    return data, body


# 1. 必备件
for rel in REQUIRED:
    p = ROOT / rel
    report(OK if p.exists() and p.stat().st_size > 0 else BAD, f"必备件 {rel}" if p.exists() else f"缺失必备件 {rel}")

# 2. SKILL.md frontmatter 与篇幅
skill_md = ROOT / "SKILL.md"
if skill_md.exists():
    text = skill_md.read_text(encoding="utf-8")
    fm, body = split_frontmatter(text)
    report(OK if fm.get("name") == "seo-geo-aeo-audit-skill" else BAD, f"frontmatter name={fm.get('name')}")
    desc = fm.get("description", "")
    report(OK if 120 <= len(desc) <= 1024 else WARN if len(desc) < 120 else BAD, f"description 长度 {len(desc)}")
    lines = len(text.splitlines())
    report(OK if lines <= 500 else WARN, f"SKILL.md 行数 {lines}（建议 ≤500）")
    for sec in ("运行纪律", "问题路由", "招式", "心智模型", "启发式", "常见误读", "边界", "参考文件索引"):
        report(OK if sec in body else BAD, f"SKILL.md 含「{sec}」")
    report(OK if "sga-1.0.0" in text else BAD, "SKILL.md 声明规则版本")

# 3. 78 项唯一 ID 单一事实源
checks_md = ROOT / "references" / "checks.md"
ids, modes = [], {}
if checks_md.exists():
    for line in checks_md.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| SGA-"):
            continue
        cols = [c.strip().replace("`", "") for c in line.strip().strip("|").split("|")]
        if len(cols) >= 8:
            ids.append(cols[0])
            modes[cols[0]] = cols[3]
    report(OK if len(ids) == 78 else BAD, f"检查清单条目数 {len(ids)}（应为 78）")
    report(OK if len(set(ids)) == len(ids) else BAD, f"ID 唯一性 {len(set(ids))}/{len(ids)}")
    report(OK if set(modes.values()) <= {"rule", "ai", "owner"} else BAD, "mode 取值合法")
    report(OK if "sga-1.0.0" in checks_md.read_text(encoding="utf-8") else BAD, "checks.md 声明规则版本")

engine = ROOT / "scripts" / "audit_site.py"
if engine.exists():
    src = engine.read_text(encoding="utf-8")
    rule_missing = [cid for cid in ids if modes.get(cid) == "rule" and f'"{cid}"' not in src]
    report(OK if not rule_missing else BAD,
           f"mode=rule 项全部落判定（{sum(1 for m in modes.values() if m=='rule')} 项）"
           if not rule_missing else f"rule 项缺失：{rule_missing[:8]}")
    has_generic = 'r["mode"] == "ai"' in src and 'r["mode"] == "owner"' in src
    report(OK if has_generic else BAD, "ai / owner 项由证据包与待确认分支统一处理")

# 4. 双语 README 与开源 hygiene
for rel, marker in (("README.md", "README_EN.md"), ("README_EN.md", "README.md")):
    p = ROOT / rel
    if p.exists():
        t = p.read_text(encoding="utf-8")
        report(OK if marker in t else BAD, f"{rel} 含语言切换链接")
        report(OK if "sga-1.0.0" in t or "78" in t else WARN, f"{rel} 说明检查项与规则版本")
        repo_url = "https://github.com/gtopia/seo-geo-aeo-audit-skill"
        report(OK if repo_url in t else BAD, f"{rel} 使用正式仓库地址")
        report(OK if "https://skills.sh/b/gtopia/seo-geo-aeo-audit-skill" in t else BAD,
               f"{rel} 含 skills.sh 徽标")

# 5. 公开信息 hygiene：禁止私有路径与来源标识
scan_files = [p for p in ROOT.rglob("*")
              if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts
              and p.name != "quality_check.py"
              and p.suffix.lower() in (".md", ".py", ".yml", ".txt", ".html", ".json")]
abs_path = re.compile(r"(/Users/[^\s/`)]+/|/home/[^\s/`)]+/|\b[A-Za-z]:\\\\?[A-Za-z])")
for p in scan_files:
    try:
        t = p.read_text(encoding="utf-8")
    except Exception:
        continue
    rel = p.relative_to(ROOT)
    if abs_path.search(t):
        report(BAD, f"含本机绝对路径：{rel}")

print(f"\n机检结果：{issues['bad']} ✗ / {issues['warn']} !")
sys.exit(1 if issues["bad"] else 0)
