#!/usr/bin/env python3
"""根据两个稳定版本标签之间的 commit 信息生成 Release Notes。

零第三方依赖，仅用 Python 标准库与 git。兼容 Conventional Commits、
GitHub 网页编辑器常见的自由格式英文提交，以及中文提交信息。

用法:
    python3 scripts/generate_release_notes.py --tag v1.0.0 [--from v0.9.0] [--output notes.md]
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STABLE_TAG = re.compile(r"^v\d+\.\d+\.\d+$")
CONVENTIONAL = re.compile(r"^([A-Za-z]+)(?:\([^)]+\))?!?:\s*.+")

CATEGORIES = [
    ("features", "新增功能"),
    ("fixes", "问题修复"),
    ("improvements", "体验与代码优化"),
    ("documentation", "文档"),
    ("maintenance", "工程与维护"),
    ("other", "其他变更"),
]

CONVENTIONAL_MAP = {
    "feat": "features",
    "feature": "features",
    "fix": "fixes",
    "hotfix": "fixes",
    "bugfix": "fixes",
    "revert": "fixes",
    "perf": "improvements",
    "refactor": "improvements",
    "style": "improvements",
    "improve": "improvements",
    "docs": "documentation",
    "doc": "documentation",
    "build": "maintenance",
    "ci": "maintenance",
    "chore": "maintenance",
    "test": "maintenance",
    "release": "maintenance",
}

# 顺序即从高到低的归类优先级；自由格式提交（含中文）按此识别。
HEURISTICS = [
    ("fixes", re.compile(
        r"\b(?:fix(?:es|ed|ing)?|resolve(?:s|d)?|correct(?:s|ed)?|repair(?:s|ed)?|patch)\b"
        r"|修复|修正|解决|纠正|报错|失败", re.I)),
    ("maintenance", re.compile(
        r"\b(?:ci|workflow|release|badge|github|license|workflows?|tag|repo_url)\b"
        r"|工作流|徽标|仓库地址|许可|发布|机检|CI", re.I)),
    ("documentation", re.compile(
        r"\b(?:docs?|documentation|readme|changelog|glossary|guide)\b"
        r"|文档|术语|说明|README|CHANGELOG|glossary", re.I)),
    ("improvements", re.compile(
        r"\b(?:improve(?:s|d)?|refactor(?:s|ed)?|optimiz(?:e|es|ed)|polish|simplify|enhance|clean\s*up|normalize)\b"
        r"|优化|重构|改进|调整|完善|精简|统一", re.I)),
    ("features", re.compile(
        r"\b(?:add(?:s|ed)?|introduce(?:s|d)?|support(?:s|ed)?|enable(?:s|d)?|implement(?:s|ed)?|create(?:s|d)?|build|initial)\b"
        r"|新增|支持|实现|添加|加入|建立|创建|初始化", re.I)),
]

MARKER = "<!-- generated-by-release-workflow -->"


def git(args, cwd):
    return subprocess.check_output(
        ["git"] + args, cwd=str(cwd), stderr=subprocess.PIPE, text=True
    ).strip()


def is_ancestor(ancestor, descendant, cwd):
    try:
        subprocess.check_call(
            ["git", "merge-base", "--is-ancestor", ancestor, descendant],
            cwd=str(cwd), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return True
    except subprocess.CalledProcessError:
        return False


def find_previous_tag(ref, cwd, exclude=()):
    excluded = set(exclude) | {ref}
    try:
        tags = git(["tag", "--list", "v[0-9]*.[0-9]*.[0-9]*", "--sort=-v:refname"], cwd)
    except subprocess.CalledProcessError:
        return None
    for raw in tags.splitlines():
        tag = raw.strip()
        if STABLE_TAG.match(tag) and tag not in excluded and is_ancestor(tag, ref, cwd):
            return tag
    return None


def infer_repo(cwd):
    try:
        remote = git(["remote", "get-url", "origin"], cwd)
        m = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", remote)
        if m:
            return m.group(1)
    except subprocess.CalledProcessError:
        pass
    return os.environ.get("GITHUB_REPOSITORY") or None


def classify(subject):
    m = CONVENTIONAL.match(subject)
    if m:
        kind = m.group(1).lower()
        if kind in CONVENTIONAL_MAP:
            return CONVENTIONAL_MAP[kind]
    for key, pattern in HEURISTICS:
        if pattern.search(subject):
            return key
    return "other"


def get_commits(from_ref, to_ref, cwd):
    rev = f"{from_ref}..{to_ref}" if from_ref else to_ref
    out = git(["log", rev, "--no-merges", "--format=%H%x1f%s%x1e"], cwd)
    commits = []
    for entry in out.split("\x1e"):
        entry = entry.strip()
        if not entry:
            continue
        parts = entry.split("\x1f")
        if len(parts) >= 2 and parts[0].strip() and parts[1].strip():
            commits.append((parts[0].strip(), parts[1].strip()))
    return commits


def changelog_highlights(version, cwd):
    path = cwd / "CHANGELOG.md"
    if not path.exists():
        return ""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = None
    for i, line in enumerate(lines):
        if re.match(r"^##\s+" + re.escape(version) + r"(?:\D|$)", line):
            start = i + 1
            break
    if start is None:
        return ""
    block = []
    for line in lines[start:]:
        if re.match(r"^##\s+", line):
            break
        block.append(line.replace("### ", "#### ", 1) if line.startswith("### ") else line)
    return "\n".join(block).strip()


def format_notes(tag, previous_tag, commits, repo, highlights):
    server = (os.environ.get("GITHUB_SERVER_URL") or "https://github.com").rstrip("/")
    grouped = {key: [] for key, _ in CATEGORIES}
    for sha, subject in commits:
        grouped[classify(subject)].append((sha, subject))

    lines = [MARKER, "", f"## {tag}", ""]
    if highlights:
        lines.append("### 版本要点（摘自 CHANGELOG.md）")
        lines.append("")
        lines.append(highlights)
        lines.append("")

    lines.append("### 提交明细")
    lines.append("")
    for key, title in CATEGORIES:
        items = grouped[key]
        if not items:
            continue
        lines.append(f"#### {title}")
        lines.append("")
        for sha, subject in items:
            short = sha[:7]
            link = f"{server}/{repo}/commit/{sha}" if repo else None
            suffix = f"([{short}]({link}))" if link else f"(`{short}`)"
            lines.append(f"- {subject} {suffix}")
        lines.append("")

    if not commits:
        lines.append("_本次版本无新增提交记录。_")
        lines.append("")

    if repo:
        if previous_tag:
            url = f"{server}/{repo}/compare/{previous_tag}...{tag}"
            lines.append(f"**完整变更对比**：{url}")
        else:
            url = f"{server}/{repo}/commits/{tag}"
            lines.append(f"**完整提交历史**：{url}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main():
    ap = argparse.ArgumentParser(description="Generate GitHub Release notes from commits")
    ap.add_argument("--tag", default=os.environ.get("GITHUB_REF_NAME", ""), help="稳定 semver 标签，如 v1.0.0")
    ap.add_argument("--from", dest="from_ref", help="起始标签（默认自动找上一个稳定标签）")
    ap.add_argument("--ref", help="结束引用（默认取 --tag）")
    ap.add_argument("--repo", help="owner/name（默认从 origin 或 GITHUB_REPOSITORY 推断）")
    ap.add_argument("--output", help="输出文件路径（默认打印到标准输出）")
    ap.add_argument("--cwd", default=str(ROOT), help="仓库根目录")
    args = ap.parse_args()

    tag = args.tag.strip()
    if not STABLE_TAG.match(tag):
        ap.error(f"不是稳定 semver 标签：{tag or '(空)'}")
    cwd = Path(args.cwd).resolve()
    ref = args.ref or tag
    previous_tag = args.from_ref or find_previous_tag(ref, cwd, exclude=(tag,))
    if previous_tag and not is_ancestor(previous_tag, ref, cwd):
        ap.error(f"--from {previous_tag} 不是 {ref} 的祖先提交")
    commits = get_commits(previous_tag, ref, cwd)
    repo = args.repo or infer_repo(cwd)
    highlights = changelog_highlights(tag.lstrip("v"), cwd)
    notes = format_notes(tag, previous_tag, commits, repo, highlights)

    if args.output:
        out = Path(args.output)
        if not out.is_absolute():
            out = cwd / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(notes, encoding="utf-8")
        print(f"已生成 {len(commits)} 条提交记录（{previous_tag or '首个版本'} -> {tag}）：{out}", file=sys.stderr)
    else:
        sys.stdout.write(notes)


if __name__ == "__main__":
    main()
