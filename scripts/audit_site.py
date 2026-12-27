#!/usr/bin/env python3
"""
SEO / GEO / AEO 体检 · 零依赖规则引擎（Python 3.9+ 标准库）

用法:
    python3 scripts/audit_site.py --url https://example.com \
        --market both --keyword "目标词,备选词" \
        --output report.json --markdown report.md --ai-bundle bundle.json

设计纪律:
- 78 项清单从 references/checks.md 解析，保证单一事实源与完整性门禁。
- 脚本只判客观可验证项；mode=ai 与 mode=owner 如实标 unknown，由 Agent 读证据包判读或站长确认。
- 禁止用记忆冒充当前页面内容；反爬/WAF 拦截标 unable 并说明原因，不硬刷。
- 只发 GET 请求，不做 JS 渲染；默认拒绝私有地址，--allow-private 仅用于本地样例自测。
"""

import argparse
import ipaddress
import json
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent.parent
REQ_FILE = ROOT / "references" / "checks.md"
RULES_VERSION = "sga-1.0.0"

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
BOT_UA = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"

# (UA, 国内 Tier, 海外 Tier, 用途)
CRAWLER_TABLE = [
    ("Googlebot", 2, 1, "自然搜索与 AI Overviews 检索"),
    ("Bingbot", 1, 1, "Copilot 检索底座；Kimi / DeepSeek 上游索引"),
    ("Baiduspider", 1, 0, "百度索引；文心一言主来源"),
    ("Sogou web spider", 1, 0, "搜狗/腾讯系索引；元宝主来源"),
    ("YisouSpider", 1, 0, "夸克/神马索引；通义千问主来源"),
    ("Bytespider", 1, 3, "字节自建检索；豆包主来源"),
    ("360Spider", 2, 0, "360 索引；纳米 AI 来源"),
    ("ToutiaoSpider", 2, 0, "头条内容池"),
    ("GPTBot", 2, 1, "ChatGPT 联网检索"),
    ("OAI-SearchBot", 2, 1, "ChatGPT 搜索专用检索"),
    ("ChatGPT-User", 2, 1, "ChatGPT 用户指定 URL 访问"),
    ("ClaudeBot", 2, 1, "Claude 检索与抓取"),
    ("PerplexityBot", 2, 1, "Perplexity 实时检索"),
    ("Google-Extended", 3, 2, "Gemini 训练开关"),
    ("GoogleOther", 3, 2, "Google 非排名类抓取"),
    ("Applebot", 3, 2, "Siri / Applebot"),
    ("Applebot-Extended", 3, 2, "Apple Intelligence 训练开关"),
    ("Amazonbot", 3, 2, "Alexa / Amazon AI"),
    ("FacebookBot", 3, 2, "Meta AI"),
    ("meta-externalagent", 3, 2, "Meta AI 抓取"),
    ("DuckAssistBot", 3, 2, "DuckDuckGo AI 摘要"),
    ("YouBot", 3, 2, "You.com AI 答案"),
    ("CCBot", 3, 3, "Common Crawl 训练语料"),
    ("anthropic-ai", 3, 3, "Claude 训练采集"),
    ("cohere-ai", 3, 3, "Cohere 训练采集"),
]

# (市场, AI 入口, 检索链路, 关键 UA 列表)
PLATFORM_CHAINS = [
    ("domestic", "豆包", "字节自建检索", ["Bytespider"]),
    ("domestic", "文心一言 / 百度 AI 搜索", "百度索引", ["Baiduspider"]),
    ("domestic", "元宝（混元）", "搜狗/腾讯系索引", ["Sogou web spider"]),
    ("domestic", "通义千问", "夸克/神马索引", ["YisouSpider"]),
    ("domestic", "Kimi / DeepSeek", "第三方搜索服务（Bing 索引）", ["Bingbot"]),
    ("global", "ChatGPT Search", "OpenAI 检索", ["OAI-SearchBot", "ChatGPT-User"]),
    ("global", "Perplexity", "自建实时检索", ["PerplexityBot"]),
    ("global", "Claude", "Anthropic 检索", ["ClaudeBot"]),
    ("global", "Google AI Overviews / Gemini", "Google 检索", ["Googlebot"]),
    ("global", "Copilot", "Bing 索引", ["Bingbot"]),
]

PLACEHOLDER_RX = re.compile(
    r"lorem\s+ipsum|dolor\s+sit\s+amet|coming\s+soon|under\s+construction|"
    r"site\s+is\s+being\s+built|建设中|即将上线|施工中|占位内容|待补充|TODO|YOUR_[A-Z_]+",
    re.I,
)
WAF_RX = re.compile(
    r"just a moment|attention required|verify you are human|checking your browser|"
    r"captcha|access denied|403 forbidden|enable javascript and cookies",
    re.I,
)
CJK_RX = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+")
LATIN_RX = re.compile(r"[a-z0-9][a-z0-9'\-]*", re.I)
STOP_LATIN = {
    "the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "is", "are", "with",
    "this", "that", "it", "as", "by", "at", "from", "be", "we", "you", "your", "our",
}
DEFINITION_RX = re.compile(
    r"(?:是什么|是指|指的是|就是一种|定义为|即指|^[^\s，。]{2,24}(?:是|指|为)[^，。]{4,})|"
    r"\b(?:is\s+a|is\s+an|is\s+the|refers\s+to|means)\b",
    re.I,
)
QUESTION_RX = re.compile(
    r"(什么|如何|怎么|为什么|多少|哪家|哪些|是否|可以吗|怎么办|多久|哪里|"
    r"\b(?:what|how|why|when|where|who|which|is|are|does|do|can)\b)",
    re.I,
)
DATA_RX = re.compile(
    r"\d+(?:\.\d+)?\s*(?:%|％|元|万|亿|倍|小时|分钟|天|年|月|次|人|家|ms|KB|MB|GB|px)|"
    r"\b(?:19|20)\d{2}\b|\b\d+(?:\.\d+)?\s*(?:percent|million|billion|hours|days|years)\b",
    re.I,
)
PRONOUN_RX = re.compile(r"\b(?:it|this|that|they|them|these|those|he|she)\b|它|这个|那个|它们|其|该", re.I)
UNIQUE_RX = re.compile(r"我们|实测|测试|实验|数据显示|案例|用户调研|自研|原创|our\s+test|we\s+measured|case\s+study", re.I)
SEQ_RX = re.compile(r"首先|其次|最后|第一步|第二步|步骤|综上|总结|first|second|finally|step\s+\d", re.I)
QUESTION_HEAD_RX = re.compile(r"[?？]|(?:什么|如何|怎么|为什么|多少|哪家|哪些|是否|怎么办|多久|哪里)")
GENERIC_ANCHOR_RX = re.compile(r"^(?:点击这里|这里|更多|查看详情|learn more|click here|read more|more|link)$", re.I)
TRUST_PAGE_RX = re.compile(r"(?:about|contact|privacy|关于|联系|隐私|legal|条款)", re.I)
SOCIAL_RX = re.compile(
    r"https?://(?:[a-z0-9-]*\.)?(?:linkedin\.com|twitter\.com|x\.com|facebook\.com|instagram\.com|"
    r"youtube\.com|github\.com|weibo\.com|mp\.weixin\.qq\.com|zhihu\.com|bilibili\.com|juejin\.cn)",
    re.I,
)


# --------------------------------------------------------------------------- #
# 单一事实源解析
# --------------------------------------------------------------------------- #

def parse_requirements():
    """从 references/checks.md 解析 78 个 SGA-* 项（单一事实源）。"""
    if not REQ_FILE.exists():
        raise FileNotFoundError("找不到检查清单：" + str(REQ_FILE))
    items = []
    for line in REQ_FILE.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| SGA-"):
            continue
        cols = [c.strip().replace("`", "") for c in line.strip().strip("|").split("|")]
        if len(cols) < 8:
            continue
        cid, pillar, sev, mode, max_s, require, evidence, fix = cols[:8]
        category = cid.split("-")[1]
        items.append({
            "id": cid,
            "category": category,
            "pillar": pillar,
            "sev": sev,
            "mode": mode,
            "max": int(max_s),
            "require": require,
            "evidence_hint": evidence,
            "fix": fix,
        })
    return items


# --------------------------------------------------------------------------- #
# 安全抓取
# --------------------------------------------------------------------------- #

def _check_address(url, allow_private):
    parsed = urllib.parse.urlparse(url)
    host = parsed.hostname or ""
    if host in ("localhost", "127.0.0.1", "::1"):
        return allow_private
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise ValueError("域名解析失败：" + str(exc))
    # 显式枚举本地/私有网段，避免 is_private / is_reserved 误杀代理中继地址
    blocked_v4 = [
        "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8",
        "169.254.0.0/16", "172.16.0.0/12", "192.168.0.0/16", "198.18.0.0/15", "224.0.0.0/4",
    ]
    blocked_v6 = ["::", "::1", "fc00::/7", "fe80::/10", "ff00::/8"]
    nets = [ipaddress.ip_network(n) for n in blocked_v4 + blocked_v6]
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if any(ip in net for net in nets):
            if not allow_private:
                raise ValueError("SSRF 保护：拒绝访问私有/保留地址 " + str(ip))
    return True


def fetch(url, ua=BROWSER_UA, timeout=12, allow_private=False, retries=1, insecure=False):
    """单次 GET，保留重定向链与响应头；不绕过反爬。"""
    out = {
        "url": url, "final_url": url, "status": None, "headers": {}, "body": "",
        "elapsed_ms": 0, "bytes": 0, "chain": [], "ok": False, "error": "",
        "waf_blocked": False,
    }
    try:
        _check_address(url, allow_private)
    except ValueError as exc:
        out["error"] = str(exc)
        return out
    req = urllib.request.Request(url, headers={
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml,text/plain;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }, method="GET")

    class RedirectTracker(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req_arg, fp, code, msg, headers, newurl):
            out["chain"].append({"from": req_arg.full_url, "code": code, "to": urllib.parse.urljoin(req_arg.full_url, newurl)})
            return super().redirect_request(req_arg, fp, code, msg, headers, newurl)

    handlers = [RedirectTracker()]
    if insecure:
        handlers.append(urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
    opener = urllib.request.build_opener(*handlers)
    for attempt in range(retries + 1):
        t0 = time.monotonic()
        try:
            with opener.open(req, timeout=timeout) as resp:
                raw = resp.read(3 * 1024 * 1024)
                body = raw.decode("utf-8", errors="replace")
                out.update({
                    "final_url": resp.geturl(),
                    "status": resp.status,
                    "headers": {k.lower(): v for k, v in resp.headers.items()},
                    "body": body,
                    "elapsed_ms": int((time.monotonic() - t0) * 1000),
                    "bytes": len(raw),
                    "ok": 200 <= resp.status < 400,
                })
                if WAF_RX.search(body[:4000]) or out["status"] in (403, 429):
                    out["waf_blocked"] = True
                break
        except urllib.error.HTTPError as exc:
            out.update({
                "status": exc.code,
                "final_url": exc.geturl(),
                "headers": {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {},
                "elapsed_ms": int((time.monotonic() - t0) * 1000),
                "error": "HTTP " + str(exc.code),
            })
            if exc.code in (403, 429):
                out["waf_blocked"] = True
            if exc.code >= 500 and attempt < retries:
                time.sleep(0.5)
                continue
            break
        except Exception as exc:
            out["elapsed_ms"] = int((time.monotonic() - t0) * 1000)
            out["error"] = str(exc)
            if attempt < retries:
                time.sleep(0.5)
                continue
    return out


# --------------------------------------------------------------------------- #
# HTML 解析
# --------------------------------------------------------------------------- #

class PageParser(HTMLParser):
    """提取 SEO / GEO / AEO 所需的正文、元信息、结构与语义元素。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_parts = []
        self.meta = {}
        self.links = []
        self.images = []
        self.headings = []
        self.blocks = []
        self.jsonld = []
        self.lang = ""
        self.charset = ""
        self.has_viewport = False
        self.canonical = ""
        self.robots_meta = ""
        self.table_count = 0
        self.ol_count = 0
        self.ul_count = 0
        self.li_count = 0
        self.interactive = Counter()
        self.form_count = 0
        self._skip = 0
        self._in_title = False
        self._jsonld = False
        self._jsonld_buf = []
        self._cur_tag = ""
        self._cur_parts = []
        self._block_tags = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "td", "th", "blockquote", "figcaption"}
        self._headings_tags = {"h1", "h2", "h3", "h4", "h5", "h6"}

    def _flush(self):
        text = re.sub(r"\s+", " ", "".join(self._cur_parts)).strip()
        if text:
            self.blocks.append({"tag": self._cur_tag, "text": text})
        self._cur_parts = []
        self._cur_tag = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower().strip()
            if key and a.get("content") is not None:
                self.meta[key] = a["content"].strip()
            if (a.get("charset") or "").strip():
                self.charset = a["charset"].strip()
        if tag == "link":
            rel = (a.get("rel") or "").lower().split()
            href = a.get("href") or ""
            if "canonical" in rel:
                self.canonical = href
            if "icon" in rel or "shortcut icon" in rel:
                self.links.append({"href": href, "rel": "icon", "anchor": "", "target": ""})
            if "alternate" in rel and a.get("hreflang"):
                self.links.append({"href": href, "rel": "alternate:" + a["hreflang"].lower(), "anchor": "", "target": ""})
            self.links.append({"href": href, "rel": " ".join(rel), "anchor": "", "target": ""})
        if tag == "title":
            self._in_title = True
        if tag == "script":
            self._skip += 1
            if (a.get("type") or "").lower().strip() == "application/ld+json":
                self._jsonld = True
                self._jsonld_buf = []
        if tag == "style" or tag == "noscript" or tag == "svg":
            self._skip += 1
        if tag == "a":
            self.links.append({
                "href": a.get("href") or "",
                "rel": (a.get("rel") or "").lower(),
                "anchor": "",
                "target": (a.get("target") or "").lower(),
            })
        if tag == "img":
            self.images.append({
                "src": a.get("src") or a.get("data-src") or "",
                "alt": a.get("alt"),
                "width": a.get("width") or "",
                "height": a.get("height") or "",
                "loading": (a.get("loading") or "").lower(),
            })
        if tag in self._headings_tags:
            self._cur_tag = tag
            self._cur_parts = []
        elif tag in self._block_tags and not self._cur_tag:
            self._cur_tag = tag
            self._cur_parts = []
        if tag in self._headings_tags:
            self.headings.append({"tag": tag, "text": ""})
        if tag == "table":
            self.table_count += 1
        if tag == "ol":
            self.ol_count += 1
        if tag == "ul":
            self.ul_count += 1
        if tag == "li":
            self.li_count += 1
        if tag == "form":
            self.form_count += 1
        if tag in ("input", "textarea", "canvas", "select", "button"):
            if tag == "input" and (a.get("type") or "").lower() == "file":
                self.interactive["file_input"] += 1
            else:
                self.interactive[tag] += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in ("script", "style", "noscript", "svg"):
            self._skip = max(0, self._skip - 1)
            if tag == "script" and self._jsonld:
                self.jsonld.append("".join(self._jsonld_buf).strip())
                self._jsonld = False
                self._jsonld_buf = []
        if tag in self._headings_tags and self._cur_tag == tag:
            text = re.sub(r"\s+", " ", "".join(self._cur_parts)).strip()
            if self.headings and self.headings[-1]["tag"] == tag:
                self.headings[-1]["text"] = text
            if text:
                self.blocks.append({"tag": tag, "text": text})
            self._cur_parts = []
            self._cur_tag = ""
        elif tag in self._block_tags and self._cur_tag == tag:
            self._flush()

    def handle_data(self, data):
        if self._jsonld:
            self._jsonld_buf.append(data)
            return
        if self._in_title:
            self.title_parts.append(data)
        if self._skip:
            return
        if self._cur_tag:
            self._cur_parts.append(data)

    def finish_links(self):
        """把 <a> 的锚文本填回对应链接记录。"""
        anchors = [b["text"] for b in self.blocks if b["tag"] not in self._headings_tags]
        idx = 0
        for link in self.links:
            if link["rel"] == "icon" or link["rel"].startswith("alternate:"):
                continue
            if idx < len(anchors):
                link["anchor"] = anchors[idx]
                idx += 1

    @property
    def title(self):
        return re.sub(r"\s+", " ", "".join(self.title_parts)).strip()

    @property
    def text(self):
        return " ".join(b["text"] for b in self.blocks)


def parse_html(body):
    p = PageParser()
    try:
        p.feed(body)
        p.close()
    except Exception:
        pass
    p.finish_links()
    return p


# --------------------------------------------------------------------------- #
# 文本度量：词量、n-gram、主题聚焦、段落可引用性
# --------------------------------------------------------------------------- #

def count_words(text):
    cjk = "".join(CJK_RX.findall(text))
    latin = LATIN_RX.findall(text)
    return len(cjk) + len(latin), len(cjk), len(latin)


def text_units(text):
    """混合文本切分为可比对单元：CJK 单字 + 拉丁词。"""
    out = []
    for token in re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]+|[a-z0-9][a-z0-9'\-]*", text, re.I):
        if CJK_RX.fullmatch(token):
            out.extend(list(token))
        else:
            out.append(token.lower())
    return out


def unit_overlap(phrase, keyword):
    a, b = text_units(phrase), text_units(keyword)
    if not a or not b:
        return 0.0
    ca, cb = Counter(a), Counter(b)
    shared = sum(min(ca[k], cb[k]) for k in cb)
    return round(shared / min(len(a), len(b)), 3)


STOP_CJK_1 = set(
    "的一是在不了有和人这中大为上个国我以要他时来用们生到作地于出就分对成会可主发年动同工"
    "也能下过子说产种面而方后多定行学法所民得经十三之进着等部度家电力里如水化自二理起小物"
    "现实加量都两体制机当使点从业本去把性好应开它合还因由其些然前外天政四日那社义事平形相"
    "全表间样与关各重新线内数正心反你明看原又么利比或但质气第向道命此变条只没结解问意建月"
    "公无系军很情者最立代想已通并提直题党程展五果料象员革位入常文总次品式活设及管特件长求"
    "老基资边流路级少图山统接知较将组见计别她手角期根论运农指几九区强放决西被干做必战先回"
    "则任取据处队南给色光门即保治北造百规热领七海口东导器压志世金增争济阶油思术极交受联什"
    "认六共权收证改清己美再采转更单风切打白教速花带安场身车例真务具万每目至达走积示议声报"
    "斗完类八离华名确才科张信马节话米整空元况今集温传土许步群广石记需段研界拉林律叫且究观"
    "越织装影算低持音众书布复容儿须际商非验连断深难近矿千周委素技备半办青省列习响约支般史"
    "感劳便团往酸历市克何除消构府称太准精值号率族维划选标写存候毛亲快效斯院查江型眼王按格"
    "养易置派层片始却专状育厂京识适属圆包火住调满县局照参红细引听该铁价严首底液官德随病苏"
    "失尔死讲配女黄推显谈罪神艺呢席含企望食"
)


def ngram_leaderboard(text, per_n=15):
    """中英文混合 1~5 词/字组合密度榜（中文 1 字榜过滤高频虚词）。"""
    cjk_total = sum(len(x) for x in CJK_RX.findall(text))
    latin_tokens = [t.lower() for t in LATIN_RX.findall(text) if t.lower() not in STOP_LATIN]
    latin_total = len(latin_tokens)
    boards = {}
    for n in range(1, 6):
        counts = Counter()
        for run in CJK_RX.findall(text):
            for i in range(len(run) - n + 1):
                gram = run[i:i + n]
                if n == 1 and gram in STOP_CJK_1:
                    continue
                counts[gram] += 1
        if latin_total >= n:
            for i in range(latin_total - n + 1):
                counts[" ".join(latin_tokens[i:i + n])] += 1
        total = cjk_total + latin_total
        if total <= 0:
            boards[str(n)] = []
            continue
        rows = []
        for phrase, cnt in counts.most_common(per_n * 4):
            if cnt < 2:
                continue
            is_cjk = bool(CJK_RX.search(phrase))
            denom = cjk_total if is_cjk else latin_total
            density = round(cnt / denom * 100, 2) if denom else 0.0
            rows.append({
                "phrase": phrase, "count": cnt, "density": density,
                "occupancy": round(density * n, 2),
            })
            if len(rows) >= per_n:
                break
        boards[str(n)] = rows
    return boards


def measure_keyword(keyword, title, description, h1, subheadings, url, text, first100, boards, word_total):
    kw_units = text_units(keyword)
    kw_norm = "".join(kw_units) if any(CJK_RX.fullmatch(u) for u in kw_units) else keyword.lower()
    body_lower = text.lower()
    count = body_lower.count(kw_norm) if kw_norm else 0
    density = round(count / max(1, word_total) * 100, 2)
    cov = {
        "title": unit_overlap(title, keyword),
        "description": unit_overlap(description, keyword),
        "h1": unit_overlap(h1, keyword),
        "subheading": max([unit_overlap(h, keyword) for h in subheadings] or [0.0]),
        "url": unit_overlap(urllib.parse.unquote(url), keyword),
        "first100": unit_overlap(first100, keyword),
    }
    best_cov, best_rank = 0.0, None
    for n in range(1, 6):
        for rank, row in enumerate(boards.get(str(n), [])):
            c = unit_overlap(row["phrase"], keyword)
            if c > best_cov:
                best_cov, best_rank = c, rank + 1
    focus = (
        0.25 * cov["title"] + 0.25 * cov["h1"] + 0.10 * cov["url"]
        + 0.20 * min(1.0, density / 3.0 if len(kw_units) == 1 else min(1.0, count / 3.0))
        + 0.20 * (max(0.0, 1.0 - (best_rank - 1) / 10.0) if best_rank and best_cov >= 0.99 else 0.0)
    )
    return {
        "keyword": keyword, "count": count, "density": density,
        "coverage": cov, "best_coverage": best_cov, "best_rank": best_rank,
        "focus": round(focus * 100, 1),
    }


def score_paragraph(text, prev_heading=""):
    """段落可引用性五维启发式（0–100，准备度信号，不冒充引用率）。"""
    total_chars, cjk_n, latin_n = count_words(text)
    sentences = [s.strip() for s in re.split(r"[。！？.!?\n]", text) if s.strip()]
    avg_len = total_chars / max(1, len(sentences))
    question_bonus = bool(QUESTION_HEAD_RX.search(prev_heading))
    definition = bool(DEFINITION_RX.search(text[:120]))
    early_answer = bool(DEFINITION_RX.search(text[:60])) or bool(DATA_RX.search(text[:60]))

    answer_block = (
        30 + (20 if definition else 0) + (15 if early_answer else 0)
        + (15 if question_bonus else 0) + (20 if 8 <= avg_len <= 28 else 5)
    )
    pronouns = len(PRONOUN_RX.findall(text))
    pronoun_density = pronouns / max(1, total_chars) * 100
    ideal = 150 <= total_chars <= 300
    has_proper = bool(re.search(r"[A-Z][a-z]{2,}|《[^》]+》|\"[^\"]{2,}\"", text))
    self_containment = (
        30 + (25 if ideal else 12 if 80 <= total_chars <= 450 else 0)
        + (25 if pronoun_density < 1.0 else 10 if pronoun_density < 3.0 else 0)
        + (20 if has_proper else 0)
    )
    structure = (
        30 + (25 if 10 <= avg_len <= 25 else 10)
        + (25 if SEQ_RX.search(text) else 0)
        + (20 if re.search(r"^[•\-*\d]+[\.、)]", text.strip()) or "，" in text else 0)
    )
    data_points = len(DATA_RX.findall(text))
    data_density = min(100, 25 + data_points * 15)
    uniqueness = min(100, 20 + (40 if UNIQUE_RX.search(text) else 0) + (40 if data_points >= 2 else 0))

    overall = (
        0.30 * answer_block + 0.25 * self_containment + 0.20 * structure
        + 0.15 * data_density + 0.10 * uniqueness
    )
    return {
        "total": round(overall, 1),
        "breakdown": {
            "answer_block": round(answer_block, 1),
            "self_containment": round(self_containment, 1),
            "structure": round(structure, 1),
            "data_density": round(data_density, 1),
            "uniqueness": round(uniqueness, 1),
        },
        "chars": total_chars,
    }


# --------------------------------------------------------------------------- #
# robots 与平台链路
# --------------------------------------------------------------------------- #

def parse_robots(body):
    directives = defaultdict(lambda: {"allow": [], "disallow": []})
    sitemaps, signals = [], []
    current = []
    for raw in body.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = [x.strip() for x in line.split(":", 1)]
        k = key.lower()
        if k == "user-agent":
            current = [u.strip().lower() for u in val.split(",") if u.strip()]
        elif k == "disallow" and current:
            for ua in current:
                directives[ua]["disallow"].append(val)
        elif k == "allow" and current:
            for ua in current:
                directives[ua]["allow"].append(val)
        elif k == "sitemap" and val:
            sitemaps.append(val)
        elif k == "content-signal":
            signals.append(val)
    return {"directives": dict(directives), "sitemaps": sitemaps, "content_signal": signals}


def parse_sitemap_urls(body):
    return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body, re.I)


def crawler_status(ua, robots_parsed, has_robots):
    if not has_robots:
        return "NO_ROBOTS_TXT"
    d = robots_parsed["directives"]
    ua_l = ua.lower()
    if ua_l in d:
        dis = d[ua_l]["disallow"]
        if "/" in dis:
            return "BLOCKED"
        if dis:
            return "PARTIALLY_BLOCKED"
        return "ALLOWED"
    if "*" in d:
        dis = d["*"]["disallow"]
        if "/" in dis:
            return "BLOCKED_BY_WILDCARD"
        if dis:
            return "PARTIALLY_BLOCKED"
    return "ALLOWED_BY_DEFAULT" if "*" in d else "NOT_MENTIONED"


def market_tier_crawlers(market):
    out = []
    for ua, cn, gl, purpose in CRAWLER_TABLE:
        tier = cn if market == "domestic" else gl
        if market == "both":
            tier = max(cn, gl)
            if cn == 0 or gl == 0:
                tier = cn or gl
        if tier in (1, 2):
            out.append({"ua": ua, "tier": tier, "purpose": purpose})
    return out


def platform_chain_results(market, robots_parsed, has_robots):
    chosen = [c for c in PLATFORM_CHAINS if market == "both" or c[0] == market]
    out = []
    for m, name, chain, uas in chosen:
        statuses = {ua: crawler_status(ua, robots_parsed, has_robots) for ua in uas}
        blocked = any(s in ("BLOCKED", "BLOCKED_BY_WILDCARD") for s in statuses.values())
        partial = any(s == "PARTIALLY_BLOCKED" for s in statuses.values())
        verdict = "阻断" if blocked else "部分可达" if partial else "可达"
        out.append({
            "market": m, "entry": name, "chain": chain,
            "required_ua": uas, "statuses": statuses, "verdict": verdict,
        })
    return out


# --------------------------------------------------------------------------- #
# 页面分析
# --------------------------------------------------------------------------- #

def analyze_page(parsed, url, keywords, market):
    title = parsed.title
    description = parsed.meta.get("description", "")
    h1s = [h["text"] for h in parsed.headings if h["tag"] == "h1" and h["text"]]
    h1 = h1s[0] if h1s else ""
    subheadings = [h["text"] for h in parsed.headings if h["tag"] in ("h2", "h3", "h4") and h["text"]]
    text = parsed.text
    word_total, cjk_n, latin_n = count_words(text)
    first100 = text[:100]
    boards = ngram_leaderboard(text)

    # 未指定关键词时从标题或 2 词密度榜提取弱口径主题词
    auto_keyword = False
    if not keywords:
        auto_keyword = True
        candidate = ""
        for row in boards.get("2", []):
            if len(row["phrase"]) >= 4:
                candidate = row["phrase"]
                break
        keywords = [candidate or title[:12] or (h1[:12] if h1 else "")]
    kw_results = [measure_keyword(k, title, description, h1, subheadings, url, text, first100, boards, word_total)
                  for k in keywords]
    primary = max(kw_results, key=lambda x: x["focus"])

    # 段落可引用性
    paragraphs = []
    prev_heading = ""
    for b in parsed.blocks:
        if b["tag"] in ("h1", "h2", "h3", "h4", "h5", "h6"):
            prev_heading = b["text"]
            continue
        if b["tag"] in ("p", "li", "blockquote", "td") and count_words(b["text"])[0] >= 30:
            scored = score_paragraph(b["text"], prev_heading)
            paragraphs.append({"tag": b["tag"], "heading": prev_heading, "text": b["text"][:400], **scored})
    paragraphs.sort(key=lambda x: x["total"], reverse=True)

    # 标题层级跳级
    levels = [int(h["tag"][1]) for h in parsed.headings if h["text"]]
    jumps = sum(1 for i in range(1, len(levels)) if levels[i] - levels[i - 1] > 1)

    return {
        "url": url,
        "title": title,
        "title_len": len(title),
        "description": description,
        "description_len": len(description),
        "canonical": parsed.canonical,
        "robots_meta": parsed.meta.get("robots", ""),
        "viewport": parsed.meta.get("viewport", ""),
        "lang": parsed.lang,
        "charset": parsed.charset,
        "og": {k: v for k, v in parsed.meta.items() if k.startswith("og:")},
        "twitter": {k: v for k, v in parsed.meta.items() if k.startswith("twitter:")},
        "h1s": h1s,
        "heading_levels": levels,
        "heading_jumps": jumps,
        "h2_count": sum(1 for h in parsed.headings if h["tag"] == "h2" and h["text"]),
        "subheadings": subheadings,
        "question_headings": [h for h in subheadings if QUESTION_HEAD_RX.search(h)],
        "word_total": word_total,
        "cjk_chars": cjk_n,
        "latin_words": latin_n,
        "first100": first100,
        "text": text,
        "text_bytes": len(text.encode("utf-8")),
        "ngram_top": boards,
        "auto_keyword": auto_keyword,
        "keywords": kw_results,
        "primary_keyword": primary,
        "paragraphs": paragraphs,
        "citability_avg": round(sum(p["total"] for p in paragraphs) / len(paragraphs), 1) if paragraphs else 0.0,
        "interactive": dict(parsed.interactive),
        "form_count": parsed.form_count,
        "table_count": parsed.table_count,
        "ol_count": parsed.ol_count,
        "ul_count": parsed.ul_count,
        "li_count": parsed.li_count,
        "links": parsed.links,
        "images": parsed.images,
        "jsonld": parsed.jsonld,
        "definition_sentences": len(DEFINITION_RX.findall(text)),
        "visible_dates": len(re.findall(r"(?:19|20)\d{2}[-年/.](?:0?[1-9]|1[0-2])[-月/.](?:0?[1-9]|[12]\d|3[01])", text)),
        "data_points": len(DATA_RX.findall(text)),
        "unique_signals": len(UNIQUE_RX.findall(text)),
        "placeholder_hits": list(dict.fromkeys(m.group(0) for m in PLACEHOLDER_RX.finditer(text)))[:5],
    }


# --------------------------------------------------------------------------- #
# 78 项判定
# --------------------------------------------------------------------------- #

def setv(result, cid, status, evidence, fix="", score=None, note="", effort=""):
    item = result["items"][cid]
    item["status"] = status
    item["evidence"] = evidence
    if fix:
        item["fix"] = fix
    if effort:
        item["effort"] = effort
    if score is not None:
        item["score"] = score
    elif status == "pass":
        item["score"] = item["max"]
    else:
        item["score"] = 0
    if note:
        item["note"] = note


def truncate(s, n=160):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[:n] + "…"


def infer_page_type(home, url):
    path = urllib.parse.urlparse(url).path.lower()
    if re.search(r"(?:faq|question|问答)", path) or "faq" in home["title"].lower():
        return "FAQPage"
    if re.search(r"(?:blog|article|post|guide|news|文章|指南)", path):
        return "Article"
    if re.search(r"(?:product|item|shop|产品)", path):
        return "Product"
    if re.search(r"(?:service|solution|服务)", path):
        return "Service"
    if re.search(r"(?:about|contact|privacy|关于|联系)", path):
        return "Organization"
    return "Organization/WebSite"


def evaluate(ctx, reqs):
    """按 78 项单一事实源逐条落状态与证据。"""
    result = {
        "items": {r["id"]: {
            "id": r["id"], "category": r["category"], "pillar": r["pillar"],
            "sev": r["sev"], "mode": r["mode"], "max": r["max"],
            "require": r["require"], "fix": r["fix"], "evidence_hint": r["evidence_hint"],
            "status": "unknown", "score": 0, "evidence": "", "note": "",
            "effort": "中",
        } for r in reqs},
    }
    home = ctx["home"]
    parsed = ctx["home_parsed"]
    robots = ctx["robots"]
    has_robots = ctx["has_robots"]
    rp = ctx["robots_parsed"]
    market = ctx["market"]
    kw = home["primary_keyword"]
    keyword_mode = "auto" if home["auto_keyword"] else "user"
    pages = ctx["pages"]
    home_url = ctx["home_url"]
    site_root = ctx["site_root"]
    fetch_home = ctx["fetch_home"]
    chains = ctx["platform_chains"]

    # ---- A. CRAWL ----
    ok = fetch_home["ok"] and not fetch_home["waf_blocked"]
    setv(result, "SGA-CRAWL-01", "pass" if ok else "fail",
         f"HTTP {fetch_home['status']} · 最终 URL {fetch_home['final_url']} · 耗时 {fetch_home['elapsed_ms']}ms · HTML {fetch_home['bytes']//1024}KB"
         + (" · 检测到 WAF/反爬挑战" if fetch_home["waf_blocked"] else ""),
         "检查服务器状态与 WAF 规则；反爬站点需在浏览器核实 robots.txt 与关键页",
         effort="中")
    if fetch_home["waf_blocked"]:
        result["items"]["SGA-CRAWL-01"]["note"] = "WAF 拦截时 robots 与内容结果均不可靠，需人工复核"

    core_search = ["Googlebot", "Bingbot"]
    if market in ("domestic", "both"):
        core_search += ["Baiduspider", "Sogou web spider", "YisouSpider"]
    core_status = {ua: crawler_status(ua, rp, has_robots) for ua in core_search}
    core_blocked = [ua for ua, s in core_status.items() if s in ("BLOCKED", "BLOCKED_BY_WILDCARD")]
    setv(result, "SGA-CRAWL-02", "fail" if core_blocked else "pass",
         "核心搜索爬虫：" + ", ".join(f"{ua}={s}" for ua, s in core_status.items()),
         "删除全站 Disallow: /，对核心搜索爬虫显式 Allow: /",
         effort="小")

    tier1 = [c["ua"] for c in market_tier_crawlers(market) if c["tier"] == 1]
    tier1_status = {ua: crawler_status(ua, rp, has_robots) for ua in tier1}
    tier1_blocked = [ua for ua, s in tier1_status.items() if s in ("BLOCKED", "BLOCKED_BY_WILDCARD")]
    setv(result, "SGA-CRAWL-03", "fail" if tier1_blocked else "pass",
         f"市场 {market} Tier1 放行 {len(tier1)-len(tier1_blocked)}/{len(tier1)}；"
         + ", ".join(f"{ua}={s}" for ua, s in tier1_status.items()),
         "按 references/crawlers.md 放行本市场 Tier1 爬虫，不要照搬只封 Bytespider 的海外模板",
         effort="小")

    robots_meta = home["robots_meta"]
    x_robots = fetch_home["headers"].get("x-robots-tag", "")
    denied = re.findall(r"noindex|none|noai|noimageai", robots_meta + " " + x_robots, re.I)
    setv(result, "SGA-CRAWL-04", "fail" if denied else "pass",
         f"meta robots='{truncate(robots_meta, 60)}' · X-Robots-Tag='{truncate(x_robots, 60)}'"
         + (f" · 命中 {sorted(set(x.lower() for x in denied))}" if denied else ""),
         "删除误配的 noindex / noai，检查模板与 CDN 响应头默认值",
         effort="小")

    setv(result, "SGA-CRAWL-05", "pass" if has_robots and rp["sitemaps"] else "fail" if has_robots else "unable",
         f"robots.txt 存在={has_robots} · Sitemap 声明={rp['sitemaps'] or '无'} · UA 段={len(rp['directives'])}",
         "在根目录发布有效 robots.txt 并附 Sitemap 绝对地址",
         effort="小")

    sitemap_ok = ctx["sitemap_ok"] and len(ctx["sitemap_urls"]) > 0
    setv(result, "SGA-CRAWL-06", "pass" if sitemap_ok else "unable" if ctx["sitemap_waf"] else "fail",
         f"sitemap.xml HTTP {ctx['sitemap_status']} · URL 数 {len(ctx['sitemap_urls'])}",
         "生成 XML sitemap 并在 robots.txt 声明，提交至搜索资源平台",
         effort="中")

    jump_cnt = len(ctx["chain"])
    params = bool(re.search(r"(?:\?|&)(?:sid|session|phpsessid|jsessionid)=", home_url, re.I))
    setv(result, "SGA-CRAWL-07", "fail" if jump_cnt > 2 or params else "pass",
         f"重定向 {jump_cnt} 跳 · 会话参数={params} · 最终 URL {fetch_home['final_url']}",
         "统一 301 到规范域名并消除多跳与参数化 URL",
         effort="中")

    https_ok = urllib.parse.urlparse(fetch_home["final_url"]).scheme == "https"
    setv(result, "SGA-CRAWL-08", "pass" if https_ok else "fail",
         f"最终协议={urllib.parse.urlparse(fetch_home['final_url']).scheme} · HTTP={ctx['http_upgrade']}",
         "部署有效 TLS 证书并全站 301 到 HTTPS",
         effort="中")

    ssr_ok = home["word_total"] >= 50
    setv(result, "SGA-CRAWL-09", "pass" if ssr_ok else "fail",
         f"首屏原始 HTML 可见正文 {home['word_total']} 字/词（中文 {home['cjk_chars']} 字，英文 {home['latin_words']} 词）"
         + ("" if ssr_ok else " · 疑似纯客户端渲染空壳"),
         "先做服务端渲染 / SSG / 预渲染，让首屏 HTML 含正文，再谈补页脚与 Schema",
         effort="大")

    ai_decl = ctx["ai_declarations"]
    setv(result, "SGA-CRAWL-10", "pass" if ai_decl else "fail",
         "；".join(ai_decl) if ai_decl else "未检出 llms.txt / ai.txt / Content-Signal",
         "补静态 llms.txt 站点导航与 Content-Signal（选填弱加分；平台采纳未经官方确认）",
         effort="小")

    # ---- B. META ----
    title_len = home["title_len"]
    title_ok = title_len > 0 and title_len <= (32 if home["cjk_chars"] > home["latin_words"] else 65)
    setv(result, "SGA-META-01", "pass" if title_ok else "fail",
         f"Title='{truncate(home['title'], 80)}'（{title_len} 字符）",
         "把核心主题前置到 Title 并控制在建议长度；已有流量页列入保护名单",
         effort="小")
    desc_len = home["description_len"]
    desc_ok = desc_len >= 20 and desc_len <= (90 if home["cjk_chars"] > home["latin_words"] else 165)
    setv(result, "SGA-META-02", "pass" if desc_ok else "fail",
         f"Description='{truncate(home['description'], 80)}'（{desc_len} 字符）",
         "补一句概括页面价值与差异化信息的高质量描述",
         effort="小")
    canon = home["canonical"]
    canon_ok = bool(canon) and canon.startswith("http") and urllib.parse.urlparse(canon).netloc == urllib.parse.urlparse(fetch_home["final_url"]).netloc
    setv(result, "SGA-META-03", "pass" if canon_ok else "fail",
         f"canonical='{truncate(canon, 100)}' · 最终 URL='{fetch_home['final_url']}'",
         "补自指绝对 URL canonical；镜像/参数页统一指向规范 URL",
         effort="小")
    setv(result, "SGA-META-04", "pass" if "width=device-width" in home["viewport"].lower() else "fail",
         f"viewport='{truncate(home['viewport'], 80)}'",
         "在 <head> 补 <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">",
         effort="小")
    setv(result, "SGA-META-05", "pass" if home["lang"] and home["charset"] else "fail",
         f"lang='{home['lang']}' · charset='{home['charset']}'",
         "补 lang 与 UTF-8 charset 声明",
         effort="小")
    og = home["og"]
    og_ok = all(og.get(k) for k in ("og:title", "og:description", "og:image"))
    setv(result, "SGA-META-06", "pass" if og_ok else "fail",
         "OG 字段=" + (", ".join(sorted(og)) if og else "无"),
         "补齐 og:title / og:description / og:image，图片用绝对 HTTPS URL",
         effort="小")
    tw = home["twitter"]
    setv(result, "SGA-META-07", "pass" if tw.get("twitter:card") else "fail",
         "Twitter 字段=" + (", ".join(sorted(tw)) if tw else "无"),
         "补 twitter:card=summary_large_image 与对应字段",
         effort="小")
    favicons = [l for l in home["links"] if l["rel"] == "icon"]
    setv(result, "SGA-META-08", "pass" if favicons else "fail",
         "favicon 声明=" + (truncate(favicons[0]["href"], 80) if favicons else "无"),
         "根目录放 favicon.ico 并在 <head> 声明",
         effort="小")

    # ---- C. CONTENT ----
    h1s = home["h1s"]
    setv(result, "SGA-CONTENT-01", "pass" if len(h1s) == 1 and len(h1s[0]) <= 60 else "fail",
         f"H1 数量={len(h1s)} · 内容={[truncate(x, 50) for x in h1s[:3]]}",
         "合并为唯一主 H1，长度合理且表达页面主题",
         effort="小")
    h_ok = len(h1s) == 1 and home["heading_jumps"] == 0 and home["h2_count"] >= 2
    setv(result, "SGA-CONTENT-02", "pass" if h_ok else "fail",
         f"H1={len(h1s)} · H2={home['h2_count']} · 跳级={home['heading_jumps']} · 标题序列={home['heading_levels'][:20]}",
         "按逻辑重排 H1→H2→H3，把核心子主题提升为 H2",
         effort="中")
    wc = home["word_total"]
    setv(result, "SGA-CONTENT-03", "pass" if wc >= 300 else "fail",
         f"正文 {wc} 字/词（中文 {home['cjk_chars']} 字，英文 {home['latin_words']} 词）",
         "扩写主题页或新增深度内容；工具页需有可索引的原创说明",
         effort="大")
    ratio = home["text_bytes"] / max(1, fetch_home["bytes"])
    setv(result, "SGA-CONTENT-04", "pass" if ratio >= 0.06 else "fail",
         f"可见文本 {home['text_bytes']}B / HTML {fetch_home['bytes']}B = {ratio*100:.1f}%",
         "精简模板与内联脚本，把主体内容放进语义化正文标签",
         effort="中")
    setv(result, "SGA-CONTENT-05", "pass" if not home["placeholder_hits"] else "fail",
         "占位词命中=" + (", ".join(home["placeholder_hits"]) if home["placeholder_hits"] else "无"),
         "移除占位内容，替换为真实成品页",
         effort="小")
    opening = home["first100"]
    opening_ok = bool(DEFINITION_RX.search(opening)) or bool(DATA_RX.search(opening)) or bool(
        re.search(r"核心|结论|主要|本指南|本文说明|适用于|overview|in this guide", opening, re.I))
    setv(result, "SGA-CONTENT-09", "pass" if opening_ok else "fail",
         f"开篇 100 字/词='{truncate(opening, 90)}' · 定义/结论信号={opening_ok}",
         "在首段直接回答「这是什么 / 能解决什么」，删掉铺垫套话",
         effort="小")
    interactive = home["interactive"]
    has_interactive = any(k in interactive for k in ("file_input", "textarea", "canvas", "input", "select"))
    cta_count = len(re.findall(r"(?:try\s+now|立即体验|开始使用|get\s+started)", home["text"], re.I))
    intent_evidence = (
        f"交互信号={interactive or '无'} · 表单={home['form_count']} · "
        f"跳转式 CTA={cta_count} · "
        f"正文 {wc} 字/词"
    )
    if has_interactive and wc >= 100:
        setv(result, "SGA-CONTENT-06", "pass", "当页检测到交互元素：" + intent_evidence,
             "保持当页承接，避免把核心能力迁移到外部跳转页", effort="中")
    elif wc >= 300:
        setv(result, "SGA-CONTENT-06", "unknown", "有正文但无明确交互信号，需 Agent 判读：" + intent_evidence,
             "确认页面是否当页满足搜索意图，而非纯跳转落地页", effort="中")
    else:
        setv(result, "SGA-CONTENT-06", "unknown", "证据不足，需 Agent 判读：" + intent_evidence,
             "把核心功能或决策信息放在目标页当页", effort="大")

    # ---- D. TOPIC ----
    cov = kw["coverage"]
    if keyword_mode == "auto":
        for cid in ("SGA-TOPIC-01", "SGA-TOPIC-02", "SGA-TOPIC-03", "SGA-TOPIC-04",
                    "SGA-TOPIC-05", "SGA-TOPIC-06", "SGA-TOPIC-07", "SGA-TOPIC-08"):
            setv(result, cid, "na", "未指定目标关键词，主题项按自动提取词做弱口径参考，不按用户目标判分",
                 "传入 --keyword 以获得主题聚焦的正式判定", score=0)
            result["items"][cid]["note"] = "keyword_mode=auto"
    else:
        setv(result, "SGA-TOPIC-01", "pass" if cov["title"] >= 0.99 else "fail",
             f"关键词「{kw['keyword']}」Title 覆盖={cov['title']:.0%} · Title='{truncate(home['title'], 60)}'",
             "把主关键词前置到 Title；品牌词按品牌口径放宽", effort="小")
        setv(result, "SGA-TOPIC-02", "pass" if cov["description"] >= 0.99 else "fail",
             f"Description 覆盖={cov['description']:.0%}",
             "在描述中自然出现一次主关键词", effort="小")
        setv(result, "SGA-TOPIC-03", "pass" if cov["h1"] >= 0.99 else "fail",
             f"H1 覆盖={cov['h1']:.0%} · H1='{truncate(h1s[0] if h1s else '', 60)}'",
             "用包含主关键词的 H1 表达页面主题", effort="小")
        setv(result, "SGA-TOPIC-04", "pass" if cov["subheading"] >= 0.99 and cov["first100"] >= 0.99 else "fail",
             f"H2/H3 覆盖={cov['subheading']:.0%} · 开头100词覆盖={cov['first100']:.0%}",
             "在首段与 1–2 个子标题中自然覆盖主题词", effort="小")
        slug = urllib.parse.unquote(urllib.parse.urlparse(home_url).path.rstrip("/").split("/")[-1])
        latin_kw = bool(re.search(r"[a-z]{3,}", kw["keyword"], re.I))
        if not latin_kw:
            setv(result, "SGA-TOPIC-05", "na", "中文关键词或首页路径不适用英文 slug 判定",
                 "新建页面可使用语义化短 slug，已有收录 URL 不轻易改", score=0)
        else:
            slug_ok = unit_overlap(slug, kw["keyword"]) >= 0.6
            setv(result, "SGA-TOPIC-05", "pass" if slug_ok else "fail",
                 f"slug='{truncate(slug, 60)}' · 关键词覆盖={unit_overlap(slug, kw['keyword']):.0%}",
                 "新建页面使用语义化短 slug，已有收录 URL 不轻易改", effort="小")
        single = len(text_units(kw["keyword"])) == 1
        density = kw["density"]
        density_ok = (0.5 <= density <= 5.0) if single else (kw["count"] >= 1 and density <= 3.0)
        setv(result, "SGA-TOPIC-06", "pass" if density_ok else "fail",
             f"关键词「{kw['keyword']}」正文出现 {kw['count']} 次 / {wc} 字/词，密度 {density}%",
             "删除机械重复，用同义与相关概念替代", effort="中")
        rank_ok = kw["best_rank"] is not None and kw["best_rank"] <= 10 and kw["best_coverage"] >= 0.99
        setv(result, "SGA-TOPIC-07", "pass" if rank_ok else "fail",
             f"密度榜最佳覆盖={kw['best_coverage']:.0%} · 名次={kw['best_rank'] or '未上榜'}",
             "让页面实际高频词与目标主题一致，而不是只堆在 Title", effort="中")
        focus = kw["focus"]
        setv(result, "SGA-TOPIC-08", "pass" if focus >= 55 else "fail",
             f"主题聚焦度 {focus}% · Title={cov['title']:.0%} / H1={cov['h1']:.0%} / 密度={density}% / 榜单名次={kw['best_rank'] or '未上榜'}",
             "先改内容主题，再谈结构项优化", effort="大")

    # ---- E. LINKIMG ----
    links = home["links"]
    internal = [l for l in links if l["href"] and urllib.parse.urlparse(urllib.parse.urljoin(home_url, l["href"])).netloc == urllib.parse.urlparse(home_url).netloc]
    external = [l for l in links if l["href"] and l["href"].startswith("http") and l not in internal]
    setv(result, "SGA-LINK-01", "pass" if len(set(l["href"] for l in internal)) >= 3 else "fail",
         f"同源内链 {len(set(l['href'] for l in internal))} 条（去重）",
         "从首页/相关页新增上下文内链指向孤岛页", effort="中")
    nofollow = sum(1 for l in external if any(x in l["rel"] for x in ("nofollow", "ugc", "sponsored")))
    setv(result, "SGA-LINK-02", "pass" if not external or nofollow > 0 or all(l["rel"] for l in external) else "fail",
         f"外链 {len(external)} 条 · 带 nofollow/ugc/sponsored 属性 {nofollow} 条",
         "给广告/付费/UGC 链接补对应 rel 属性", effort="小")
    anchors = [l["anchor"] for l in links if l["href"] and not l["rel"].startswith("alternate:")]
    generic = [a for a in anchors if not a.strip() or GENERIC_ANCHOR_RX.match(a.strip())]
    setv(result, "SGA-LINK-03", "pass" if not generic else "fail",
         f"锚文本 {len(anchors)} 条 · 空锚/泛用锚 {len(generic)} 条 · 示例={[truncate(x, 20) for x in generic[:3]]}",
         "用描述目标内容的词重写锚文本", effort="小")
    blank_unsafe = [l for l in links if l["target"] == "_blank" and "noopener" not in l["rel"]]
    setv(result, "SGA-LINK-04", "pass" if not blank_unsafe else "fail",
         f"新窗口外链 {sum(1 for l in links if l['target']=='_blank')} 条 · 缺 noopener {len(blank_unsafe)} 条",
         "补 rel=\"noopener noreferrer\"", effort="小")
    imgs = home["images"]
    alt_ok = sum(1 for i in imgs if i["alt"] is not None and i["alt"].strip())
    setv(result, "SGA-IMG-01", "pass" if imgs and alt_ok / len(imgs) >= 0.8 else "fail" if imgs else "na",
         f"图片 {len(imgs)} 张 · Alt 覆盖 {alt_ok}/{len(imgs)}" if imgs else "页面无图片，不适用",
         "为信息性图片补描述性 Alt，装饰图用 alt=\"\"", effort="小")
    dim_ok = sum(1 for i in imgs if i["width"] and i["height"])
    setv(result, "SGA-IMG-02", "pass" if imgs and dim_ok / len(imgs) >= 0.8 else "fail" if imgs else "na",
         f"图片 {len(imgs)} 张 · 声明宽高 {dim_ok}/{len(imgs)}" if imgs else "页面无图片，不适用",
         "补 width/height 或 CSS aspect-ratio 防止布局偏移", effort="小")
    lazy_ok = sum(1 for i in imgs if i["loading"] == "lazy")
    setv(result, "SGA-IMG-03", "pass" if imgs and lazy_ok / len(imgs) >= 0.5 else "fail" if imgs else "na",
         f"图片 {len(imgs)} 张 · loading=lazy {lazy_ok}/{len(imgs)}" if imgs else "页面无图片，不适用",
         "为下方图片补 loading=\"lazy\"，压缩并转 WebP/AVIF", effort="小")
    og_img = og.get("og:image", "")
    og_img_ok = og_img.startswith("https://") and not PLACEHOLDER_RX.search(og_img)
    setv(result, "SGA-IMG-04", "pass" if og_img_ok else "fail",
         f"og:image='{truncate(og_img, 100)}'",
         "补 1200×630 的绝对 HTTPS 分享图", effort="小")

    # ---- F. SCHEMA ----
    jsonld_blocks = home["jsonld"]
    parsed_ld = []
    json_errors = []
    for idx, raw in enumerate(jsonld_blocks):
        try:
            obj = json.loads(raw)
            parsed_ld.append(obj)
        except Exception as exc:
            json_errors.append(f"块#{idx+1}: {str(exc)[:80]}")
    setv(result, "SGA-SCHEMA-01", "fail" if json_errors else "pass" if parsed_ld else "fail",
         f"JSON-LD 块 {len(jsonld_blocks)} 个 · 解析成功 {len(parsed_ld)} 个"
         + (" · 语法错误：" + "; ".join(json_errors) if json_errors else ""),
         "修正 JSON 语法；使用标准 JSON-LD 1.1 + schema.org 词汇", effort="小")
    types = set()

    def collect_types(obj):
        if isinstance(obj, dict):
            t = obj.get("@type")
            if isinstance(t, str):
                types.add(t)
            elif isinstance(t, list):
                types.update(str(x) for x in t)
            for v in obj.values():
                collect_types(v)
        elif isinstance(obj, list):
            for v in obj:
                collect_types(v)

    for obj in parsed_ld:
        collect_types(obj)
    page_type = infer_page_type(home, home_url)
    expected = {"Article": "Article", "Product": "Product", "Service": "Service",
                "FAQPage": "FAQPage", "Organization/WebSite": "Organization"}.get(page_type, "Organization")
    type_ok = expected in types or ("Organization/WebSite" == page_type and "WebSite" in types)
    setv(result, "SGA-SCHEMA-02", "pass" if type_ok else "fail",
         f"推断页面类型={page_type} · 期望核心类型={expected} · 已检出类型={sorted(types) or '无'}",
         "按 references/schema-prescriptions.md 补对应主类型，占位符显式标注", effort="中")
    all_raw = " ".join(jsonld_blocks)
    ctx_ok = all(isinstance(o, dict) and "schema.org" in str(o.get("@context", "")) for o in parsed_ld) if parsed_ld else False
    placeholder = bool(PLACEHOLDER_RX.search(all_raw))
    setv(result, "SGA-SCHEMA-03", "pass" if ctx_ok and not placeholder else "fail",
         f"@context 合规={ctx_ok} · 占位符残留={placeholder}",
         "补 @context=https://schema.org 与必填字段，删除占位符", effort="小")
    org_names = [str(o.get("name")) for o in parsed_ld if isinstance(o, dict) and "Organization" in str(o.get("@type", "")) and o.get("name")]
    same_as = [l["href"] for l in links if SOCIAL_RX.search(l["href"])]
    entity_ok = bool(org_names or same_as)
    setv(result, "SGA-SCHEMA-04", "pass" if entity_ok else "fail",
         f"JSON-LD 组织名={org_names[:2] or '无'} · 社交主页链接={len(same_as)} 条",
         "统一品牌全称、域名与社交主页，避免实体歧义", effort="小")
    article_ok = ("Article" in types or "BlogPosting" in types) and bool(re.search(r"datePublished|dateModified", all_raw)) and bool(re.search(r'"author"', all_raw))
    setv(result, "SGA-SCHEMA-05", "pass" if article_ok else "na" if page_type != "Article" else "fail",
         f"文章类型={'Article' in types or 'BlogPosting' in types} · author={'author' in all_raw} · 日期字段={bool(re.search(r'datePublished|dateModified', all_raw))}",
         "补真实具名 author 与发布/更新时间，禁止虚构作者", effort="小")
    hreflang = [l for l in links if l["rel"].startswith("alternate:")]
    multilingual = home["lang"] and not home["lang"].lower().startswith("zh") or len(hreflang) > 0
    if not multilingual:
        setv(result, "SGA-SCHEMA-06", "na", "单语中文站点，不适用 hreflang 互指",
             "多语言上线时补互指 hreflang 与 x-default", score=0)
    else:
        langs = set(l["rel"].split(":", 1)[1] for l in hreflang)
        setv(result, "SGA-SCHEMA-06", "pass" if len(langs) >= 2 else "fail",
             f"hreflang 语言={sorted(langs) or '无'}",
             "为每种语言补互指 hreflang 与 x-default", effort="小")
    faq_visible = bool(re.search(r"(?:常见问题|FAQ|Q:|问：)", home["text"], re.I)) or any(QUESTION_HEAD_RX.search(h) for h in home["subheadings"])
    setv(result, "SGA-SCHEMA-07", "pass" if "FAQPage" in types or "HowTo" in types else "fail",
         f"可见 FAQ/步骤={faq_visible} · FAQPage/HowTo 标记={'FAQPage' in types or 'HowTo' in types}",
         "对真实可见的问答与步骤补标记，不能标记隐藏内容", effort="中")

    # ---- G. AUTH ----
    trust_urls = [l["href"] for l in links if TRUST_PAGE_RX.search(l["href"]) and l["href"].startswith("http")]
    trust_hits = {k: any(re.search(k, u, re.I) for u in trust_urls) for k in ("about|关于", "contact|联系", "privacy|隐私")}
    trust_found = sum(trust_hits.values())
    setv(result, "SGA-AUTH-01", "pass" if trust_found == 3 else "fail",
         f"信任页发现 {trust_found}/3 · {trust_hits} · 实测可访问={len(ctx['trust_pages'])}",
         "补齐并链接到全站页脚：关于我们 / 联系方式 / 隐私政策", effort="中")
    setv(result, "SGA-AUTH-06", "pass" if len(same_as) > 0 else "fail",
         f"社交/官方平台链接 {len(same_as)} 条 · {same_as[:3]}",
         "补官方账号互链并统一品牌描述口径", effort="小")
    setv(result, "SGA-AUTH-07", "pass" if home["visible_dates"] >= 1 else "fail",
         f"可见日期 {home['visible_dates']} 处 · Schema 日期字段={bool(re.search(r'datePublished|dateModified', all_raw))}",
         "标注真实发布/更新时间；大改后同步更新可见日期", effort="小")

    # ---- H. AEO ----
    qh = home["question_headings"]
    setv(result, "SGA-AEO-01", "pass" if len(qh) >= 2 else "fail",
         f"问句式 H2/H3 {len(qh)}/{len(home['subheadings'])} · 示例={[truncate(x, 40) for x in qh[:3]]}",
         "把关键小节标题改写成用户真实问法", effort="小")
    setv(result, "SGA-AEO-03", "pass" if home["definition_sentences"] >= 1 else "fail",
         f"定义句式命中 {home['definition_sentences']} 处 · 首段='{truncate(home['first100'], 80)}'",
         "为页面核心概念补一句可直接摘取的定义", effort="小")
    setv(result, "SGA-AEO-04", "pass" if home["ol_count"] >= 1 else "fail",
         f"有序列表 <ol> {home['ol_count']} 个 · <li> {home['li_count']} 项",
         "把流程改写成编号步骤，每步一个动作", effort="小")
    setv(result, "SGA-AEO-05", "pass" if home["table_count"] >= 1 else "fail",
         f"表格 <table> {home['table_count']} 个",
         "把参数与竞品对比整理成语义化表格", effort="中")
    setv(result, "SGA-AEO-06", "pass" if faq_visible and "FAQPage" in types else "fail",
         f"可见 FAQ/问句={faq_visible} · FAQPage 标记={'FAQPage' in types}",
         "增加 3–5 条真实客户问法，并配 FAQPage 标记", effort="中")

    # ---- I. GEO ----
    blocked_chains = [c["entry"] for c in chains if c["verdict"] == "阻断"]
    partial_chains = [c["entry"] for c in chains if c["verdict"] == "部分可达"]
    setv(result, "SGA-GEO-01", "fail" if blocked_chains else "pass",
         f"市场 {market} 链路 {len(chains)-len(blocked_chains)}/{len(chains)} 可达"
         + (f" · 阻断：{', '.join(blocked_chains)}" if blocked_chains else "")
         + (f" · 部分可达：{', '.join(partial_chains)}" if partial_chains else ""),
         "先修链路阻断（robots / meta / WAF / SSR），其余 77 项先不动", effort="小")
    if blocked_chains:
        result["items"]["SGA-GEO-01"]["note"] = "平台链路阻断，优先于所有其他整改项"

    ps = home["paragraphs"]
    if ps:
        avg_cit = home["citability_avg"]
        def pcard(p):
            return {"score": p["total"], "heading": truncate(p["heading"], 40), "text": truncate(p["text"], 180)}
        top5 = [pcard(p) for p in ps[:5]]
        setv(result, "SGA-GEO-02", "pass" if avg_cit >= 65 else "fail",
             f"可评估段落 {len(ps)} 个 · 可引用性均值 {avg_cit}/100 · A档 {sum(1 for p in ps if p['total']>=80)} 个",
             "优先重写 Bottom 5 段落，参照 Top 5 的句式", effort="中")
        answer_avg = round(sum(p["breakdown"]["answer_block"] for p in ps) / len(ps), 1)
        setv(result, "SGA-GEO-03", "pass" if answer_avg >= 65 else "fail",
             f"答案块质量均值 {answer_avg}/100 · 定义句 {home['definition_sentences']} 处 · 问句标题 {len(qh)} 个",
             "把结论前置、拆长句、给小标题补问法", effort="中")
        self_avg = round(sum(p["breakdown"]["self_containment"] for p in ps) / len(ps), 1)
        setv(result, "SGA-GEO-04", "pass" if self_avg >= 65 else "fail",
             f"段落自包含性均值 {self_avg}/100 · 平均段长 {round(sum(p['chars'] for p in ps)/len(ps))} 字/词",
             "补主语与专名，拆分超长段落，避免「它/这个」开头", effort="中")
    else:
        for cid in ("SGA-GEO-02", "SGA-GEO-03", "SGA-GEO-04"):
            setv(result, cid, "unable", "未提取到足够正文段落（<30 字/词），无法评估段落可引用性",
                 "先补正文内容或修复 SSR，再复测段落质量", effort="大")

    page_focus = [p["primary_keyword"]["focus"] for p in pages]
    if page_focus:
        spread = max(page_focus) - min(page_focus)
        stable = spread <= 25 and min(page_focus) >= 35
        setv(result, "SGA-GEO-07", "pass" if stable else "fail",
             f"抽样 {len(page_focus)} 页聚焦度={page_focus} · 极差={spread} · 口径={'用户关键词' if keyword_mode=='user' else '自动提取词'}",
             "统一栏目主题边界，修订偏离定位的页面", effort="中")
    else:
        setv(result, "SGA-GEO-07", "unable", "无可用抽样页，无法评估跨页一致性",
             "补正文内容或修复 SSR 后复测", effort="大")

    # ---- ai / owner 项：如实标 unknown，写入证据包 ----
    bundle = []
    sample_text = "\n".join(f"[{p['url']}] {truncate(p['text'], 1200)}" for p in pages[:3])
    for r in reqs:
        if r["mode"] == "ai":
            item = result["items"][r["id"]]
            if item["status"] == "unknown" and not item["evidence"]:
                setv(result, r["id"], "unknown",
                     "需 Agent 读 --ai-bundle 语义判读；规则引擎不作定性",
                     r["fix"], effort="中")
            elif r["mode"] == "ai" and item["status"] == "pass":
                pass  # 规则层已给出正向证据（如当页交互），保留
            bundle.append({
                "id": r["id"], "pillar": r["pillar"], "sev": r["sev"],
                "require": r["require"], "evidence_hint": r["evidence_hint"],
                "fix": r["fix"], "rule_evidence": item["evidence"],
                "rule_status": item["status"],
            })
        elif r["mode"] == "owner":
            setv(result, r["id"], "unknown",
                 "需站长或平台后台确认，本次未评估，不计入分母",
                 r["fix"], effort="中")

    ctx["paragraph_top5"] = top5 if ps else []
    ctx["paragraph_bottom5"] = [pcard(p) for p in reversed(ps) if p not in ps[:5]][:5] if len(ps) > 5 else []
    ctx["entity_types"] = sorted(types)
    ctx["page_type"] = page_type
    ctx["schema_prescription"] = page_type
    ctx["bundle"] = bundle
    ctx["sample_text"] = sample_text
    return result


# --------------------------------------------------------------------------- #
# 算分、封顶、整改排序、复检 diff
# --------------------------------------------------------------------------- #

def compute_score(result, home, keyword_mode):
    items = result["items"]
    scored = [i for i in items.values() if i["status"] in ("pass", "fail")]
    unknown = [i for i in items.values() if i["status"] == "unknown"]
    unable = [i for i in items.values() if i["status"] == "unable"]
    na = [i for i in items.values() if i["status"] == "na"]
    earned = sum(i["score"] for i in scored)
    possible = sum(i["max"] for i in scored)
    raw = round(earned / possible * 100, 1) if possible else 0.0

    caps = []
    if keyword_mode == "user":
        focus = home["primary_keyword"]["focus"]
        if focus < 15:
            caps.append({"reason": f"主题聚焦度 {focus}% < 15%", "cap": 25})
        elif focus < 35:
            caps.append({"reason": f"主题聚焦度 {focus}% < 35%", "cap": 45})
        elif focus < 55:
            caps.append({"reason": f"主题聚焦度 {focus}% < 55%", "cap": 65})
    interactive = any(k in home["interactive"] for k in ("file_input", "textarea", "canvas", "input", "select"))
    exempt = interactive and home["word_total"] >= 100
    wc = home["word_total"]
    if not exempt:
        if wc < 100:
            caps.append({"reason": f"正文 {wc} 字/词 < 100", "cap": 35})
        elif wc < 300:
            caps.append({"reason": f"正文 {wc} 字/词 < 300", "cap": 55})
        elif wc < 600:
            caps.append({"reason": f"正文 {wc} 字/词 < 600", "cap": 75})
    elif wc < 600:
        caps.append({"reason": "工具/应用页当页交互豁免词量封顶", "cap": None})

    total = raw
    for c in caps:
        if c["cap"] is not None:
            total = min(total, c["cap"])
    total = round(total, 1)
    coverage = round(len(scored) / len(items) * 100, 1)
    grade = ("优秀" if total >= 90 else "良好" if total >= 80 else "及格" if total >= 60 else "待整改")
    if coverage < 50:
        grade += "*（仅供参考）"

    dims = {}
    for pillar in ("SEO", "GEO", "AEO", "BASE"):
        ps = [i for i in scored if i["pillar"] == pillar]
        denom = sum(i["max"] for i in ps)
        dims[pillar] = {
            "score": sum(i["score"] for i in ps),
            "max": denom,
            "rate": round(sum(i["score"] for i in ps) / denom * 100, 1) if denom else None,
            "evaluated": len(ps),
        }

    p0_fail = [i for i in items.values() if i["sev"] == "P0" and i["status"] == "fail"]
    blocked = bool(p0_fail)
    verdict = "blocked" if blocked else "good" if total >= 90 else "fixes" if total >= 60 else "poor"

    return {
        "raw_score": raw, "score": total, "grade": grade, "verdict": verdict,
        "coverage": coverage, "caps": caps, "dimensions": dims,
        "counts": {
            "total": len(items), "pass": len([i for i in items.values() if i["status"] == "pass"]),
            "fail": len([i for i in items.values() if i["status"] == "fail"]),
            "unknown": len(unknown), "unable": len(unable), "na": len(na),
            "evaluated": len(scored),
        },
        "p0_fail": [i["id"] for i in p0_fail],
    }


def build_fix_list(result):
    order = {"P0": 0, "P1": 1, "P2": 2}
    eff_order = {"小": 0, "中": 1, "大": 2}
    fails = [i for i in result["items"].values() if i["status"] == "fail"]
    fails.sort(key=lambda i: (order[i["sev"]], eff_order.get(i["effort"], "中"), i["id"]))
    return [{
        "id": i["id"], "sev": i["sev"], "pillar": i["pillar"],
        "effort": i["effort"], "evidence": i["evidence"], "fix": i["fix"],
    } for i in fails]


def diff_reports(prev, cur):
    prev_items = {i["id"]: i for i in prev.get("items", [])}
    cur_items = {i["id"]: i for i in cur.get("items", [])}
    out = {"fixed": [], "still": [], "fresh": [], "unsure": []}
    for cid, c in cur_items.items():
        p = prev_items.get(cid)
        if not p:
            if c["status"] == "fail":
                out["fresh"].append(cid)
            continue
        if p["status"] == "fail" and c["status"] == "pass":
            out["fixed"].append(cid)
        elif p["status"] == "fail" and c["status"] == "fail":
            out["still"].append(cid)
        elif p["status"] != "fail" and c["status"] == "fail":
            out["fresh"].append(cid)
        elif p["status"] in ("unknown", "unable") or c["status"] in ("unknown", "unable"):
            if p["status"] != c["status"]:
                out["unsure"].append({"id": cid, "from": p["status"], "to": c["status"]})
    return out


# --------------------------------------------------------------------------- #
# 报告渲染
# --------------------------------------------------------------------------- #

def render_markdown(report):
    lines = []
    summary = report["summary"]
    ctx = report["context"]
    home = ctx["home"]
    lines.append(f"# SEO / GEO / AEO 体检报告 · {report['domain']}")
    lines.append("")
    lines.append(f"规则版本：`{RULES_VERSION}` ｜ 体检日期：{report['date']} ｜ 目标市场：{ctx['market']} ｜ 目标页：{report['target_url']}")
    lines.append(f"目标关键词：{ctx['keywords'] or '未指定（主题项按自动提取词弱口径评估）'} ｜ 抽样页数：{len(ctx['pages'])}")
    lines.append("")
    lines.append("## 结论先行")
    lines.append(f"- 总分：**{summary['score']} / 100**（{summary['grade']}）｜ 原始分 {summary['raw_score']} ｜ 评估覆盖 {summary['counts']['evaluated']}/{summary['counts']['total']} 项（{summary['coverage']}%）")
    lines.append(f"- 状态计数：pass {summary['counts']['pass']} · fail {summary['counts']['fail']} · unknown {summary['counts']['unknown']} · unable {summary['counts']['unable']} · na {summary['counts']['na']}")
    d = summary["dimensions"]
    ptotal = Counter(i["pillar"] for i in report["items"])
    lines.append("- 维度得分率（只检到已评估项）：" + " · ".join(
        f"{p} {d[p]['rate']}%（已检 {d[p]['evaluated']}/{ptotal[p]} 项）"
        for p in ("SEO", "GEO", "AEO", "BASE")))
    if summary["p0_fail"]:
        lines.append("")
        lines.append("> **阻断提示（P0）**：" + "、".join(summary["p0_fail"]) + " 未通过。爬虫或索引链路存在阻断时，其余优化作废，请按整改清单从 P0 开始。")
    if summary["caps"]:
        lines.append("- 封顶生效：" + "；".join(f"{c['reason']} → 封顶 {c['cap']}" if c["cap"] else c["reason"] for c in summary["caps"]))
    lines.append("")
    lines.append("## 关键指标卡")
    lines.append("| 指标 | 结果 |")
    lines.append("|---|---|")
    lines.append(f"| 首页 HTTP / 重定向 / 耗时 / HTML 体积 | {ctx['fetch_home']['status']} / {len(ctx['chain'])} 跳 / {ctx['fetch_home']['elapsed_ms']}ms / {ctx['fetch_home']['bytes']//1024}KB |")
    lines.append(f"| 正文词量 / 文本代码比 / 渲染方式 | {home['word_total']} 字/词 / {home['text_bytes']/max(1,ctx['fetch_home']['bytes'])*100:.1f}% / {'SSR 可索引' if home['word_total']>=50 else '疑似纯 CSR'} |")
    lines.append(f"| 主题聚焦度 / 主关键词 | {home['primary_keyword']['focus']}% / {home['primary_keyword']['keyword']}（{'用户指定' if not home['auto_keyword'] else '自动提取·弱口径'}） |")
    tier1 = [c["ua"] for c in market_tier_crawlers(ctx["market"]) if c["tier"] == 1]
    allowed = sum(1 for ua in tier1 if crawler_status(ua, ctx["robots_parsed"], ctx["has_robots"]) not in ("BLOCKED", "BLOCKED_BY_WILDCARD"))
    lines.append(f"| AI 爬虫 Tier1 放行（只检到 {allowed}/{len(tier1)} 项） | {allowed}/{len(tier1)} |")
    chains = ctx["platform_chains"]
    lines.append(f"| 平台链路可达（只检到 {len(chains)}/{len(chains)} 项） | {len([c for c in chains if c['verdict']=='可达'])}/{len(chains)} 可达；阻断：{', '.join(c['entry'] for c in chains if c['verdict']=='阻断') or '无'} |")
    lines.append(f"| 段落可引用性均值 | {home['citability_avg']}/100（可评估段落 {len(home['paragraphs'])} 个） |")
    lines.append("")
    lines.append("## 全页 1–5 词密度榜（各前 15）")
    for n in range(1, 6):
        rows = home["ngram_top"].get(str(n), [])
        if not rows:
            continue
        lines.append(f"### {n} 词/字组合")
        lines.append("| 名次 | 词组 | 次数 | 密度 | 占位 |")
        lines.append("|---:|---|---:|---:|---:|")
        for i, r in enumerate(rows, 1):
            lines.append(f"| {i} | {r['phrase']} | {r['count']} | {r['density']}% | {r['occupancy']}% |")
        lines.append("")
    if ctx["paragraph_top5"]:
        lines.append("## 段落可引用性 Top 5 / Bottom 5")
        lines.append("| 分组 | 分数 | 所属标题 | 段落摘录 |")
        lines.append("|---|---:|---|---|")
        for tag, arr in (("Top", ctx["paragraph_top5"]), ("Bottom", ctx["paragraph_bottom5"])):
            for p in arr:
                lines.append(f"| {tag} | {p['score']} | {p['heading'] or '—'} | {truncate(p['text'], 120)} |")
        lines.append("")
    lines.append("## 78 项逐项检查")
    lines.append("| ID | 支柱 | 级别 | 方式 | 状态 | 得分 | 证据 | 修复动作 |")
    lines.append("|---|---|---|---|---|---:|---|---|")
    for item in report["items"]:
        lines.append(f"| {item['id']} | {item['pillar']} | {item['sev']} | {item['mode']} | {item['status']} | {item['score']}/{item['max']} | {truncate(item['evidence'], 180).replace('|', '/')} | {truncate(item['fix'], 120).replace('|', '/')} |")
    lines.append("")
    lines.append("## 整改优先级（P0 → P1 → P2，同级内先做改动量小的）")
    if not report["fix_list"]:
        lines.append("本次未检出 fail 项。仍有 unknown / unable 项需按证据包与自查路径确认。")
    else:
        lines.append("| 优先级 | 工作量 | ID | 证据 | 修复动作 |")
        lines.append("|---|---|---|---|---|")
        for f in report["fix_list"]:
            lines.append(f"| {f['sev']} | {f['effort']} | {f['id']} | {truncate(f['evidence'], 120).replace('|', '/')} | {truncate(f['fix'], 120).replace('|', '/')} |")
    lines.append("")
    if report.get("diff"):
        diff = report["diff"]
        lines.append("## 复检对比")
        lines.append(f"- fixed：{', '.join(diff['fixed']) or '无'}")
        lines.append(f"- still：{', '.join(diff['still']) or '无'}")
        lines.append(f"- fresh：{', '.join(diff['fresh']) or '无'}")
        lines.append(f"- unsure：{len(diff['unsure'])} 项")
        lines.append("")
    lines.append(f"## 完整性门禁")
    ids = [i["id"] for i in report["items"]]
    lines.append(f"应查 {report['count_expected']} 项，已覆盖 {len(ids)} 项，唯一 ID {len(set(ids))} 个，缺失 ID：无。")
    lines.append("")
    lines.append("## 边界与免责")
    lines.append("- 本报告为内部体检口径，规则检测得出与语义判断分别标注；不代表搜索引擎或 AI 平台官方评分，不承诺排名、推荐、引用或流量。")
    lines.append("- `unknown` 为待确认、`unable` 为没拿到数据，均不等于做得差，也不计入分母；未接入 GSC / Bing WMT 时不显示性能指标。")
    lines.append("- 规则版本不同的两次诊断不做总分对比，只做逐项对比。")
    return "\n".join(lines) + "\n"


def serializable_context(ctx):
    """剔除解析器对象等不可序列化字段，保留报告所需的证据上下文。"""
    out = {}
    for k, v in ctx.items():
        if k in ("home_parsed", "bundle", "sample_text"):
            continue
        out[k] = v
    return out


def render_snapshot(report):
    s = report["summary"]
    c = report["context"]
    home = c["home"]
    ptotal = Counter(i["pillar"] for i in report["items"])
    lines = [
        f"{report['domain']} · {RULES_VERSION} · 总分 {s['score']}/100（{s['grade']}）· 覆盖 {s['counts']['evaluated']}/{s['counts']['total']} 项",
        " · ".join(f"{p} {s['dimensions'][p]['rate']}%（已检 {s['dimensions'][p]['evaluated']}/{ptotal[p]}）"
                   for p in ("SEO", "GEO", "AEO", "BASE")),
        f"P0 阻断：{', '.join(s['p0_fail']) or '无'}",
        f"正文 {home['word_total']} 字/词 · 聚焦度 {home['primary_keyword']['focus']}% · 段落可引用性 {home['citability_avg']}/100",
        f"Tier1 放行 {sum(1 for u in market_tier_crawlers(c['market']) if u['tier']==1 and crawler_status(u['ua'], c['robots_parsed'], c['has_robots']) not in ('BLOCKED','BLOCKED_BY_WILDCARD'))} 项 · 平台链路阻断 {len([x for x in c['platform_chains'] if x['verdict']=='阻断'])} 条",
        "本周最先做的三件事：",
    ]
    for f in report["fix_list"][:3]:
        lines.append(f"  - [{f['sev']}] {f['id']}：{truncate(f['fix'], 70)}")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #

def normalize_url(raw):
    raw = raw.strip()
    if not raw:
        raise ValueError("请提供目标 URL 或域名")
    if not re.match(r"^https?://", raw, re.I):
        raw = "https://" + raw
    parsed = urllib.parse.urlparse(raw)
    if not parsed.netloc:
        raise ValueError("URL 缺少主机名：" + raw)
    root = f"{parsed.scheme}://{parsed.netloc}/"
    return raw, root


def infer_market(url, lang):
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    if host.endswith(".cn") or host.endswith(".com.cn") or re.search(r"(?:baidu|qq|weixin|zhihu|taobao|jd)\.", host):
        return "domestic"
    if lang.lower().startswith("zh"):
        return "domestic"
    return "global"


def discover_pages(home_parsed, home_url, sitemap_urls, sample_limit):
    seen, out = set(), []
    candidates = []
    # 优先信任页与高信号页
    for link in home_parsed.links:
        href = link["href"]
        if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("javascript:"):
            continue
        full = urllib.parse.urljoin(home_url, href).split("#", 1)[0]
        if urllib.parse.urlparse(full).netloc != urllib.parse.urlparse(home_url).netloc:
            continue
        candidates.append(full)
    for u in sitemap_urls:
        if urllib.parse.urlparse(u).netloc == urllib.parse.urlparse(home_url).netloc:
            candidates.append(u)
    priority = [(0 if TRUST_PAGE_RX.search(u) else 1, u) for u in candidates]
    priority.sort(key=lambda x: (x[0], len(x[1])))
    for _, u in priority:
        if u in seen or u.rstrip("/") == home_url.rstrip("/"):
            continue
        seen.add(u)
        out.append(u)
        if len(out) >= max(0, sample_limit - 1):
            break
    return out


def main():
    ap = argparse.ArgumentParser(description="SEO / GEO / AEO 体检 · 零依赖规则引擎")
    ap.add_argument("--url", "--site", dest="url", help="目标 URL 或域名")
    ap.add_argument("--market", choices=("domestic", "global", "both"), default=None,
                    help="目标市场；默认按 TLD 与页面语言推断")
    ap.add_argument("--keyword", default="", help="目标关键词，逗号分隔（最多 5 个）")
    ap.add_argument("--sample-limit", type=int, default=5, help="内容页抽样数量（默认 5，上限 50）")
    ap.add_argument("--timeout", type=int, default=12, help="单次请求超时秒数（默认 12）")
    ap.add_argument("--ua", choices=("browser", "bot"), default="browser", help="抓取 UA")
    ap.add_argument("--allow-private", action="store_true", help="允许访问私有地址（仅本地样例自测）")
    ap.add_argument("--insecure", action="store_true", help="跳过 TLS 证书校验（仅用于企业代理/MITM 环境，默认关闭）")
    ap.add_argument("--output", help="完整报告 JSON 路径")
    ap.add_argument("--markdown", help="技术版 Markdown 报告路径")
    ap.add_argument("--ai-bundle", help="AI 语义判读证据包 JSON 路径")
    ap.add_argument("--compare", help="上次报告 JSON，生成复检 diff")
    ap.add_argument("--snapshot", action="store_true", help="仅输出 15 行以内快照，不写文件")
    args = ap.parse_args()

    if not args.url:
        ap.error("请提供 --url 或 --site")
    reqs = parse_requirements()
    if len(reqs) != 78:
        raise RuntimeError(f"检查清单应为 78 项，实际解析到 {len(reqs)} 项")

    def do_fetch(url, ua=BROWSER_UA, timeout=args.timeout, allow_private=args.allow_private, retries=1):
        return fetch(url, ua=ua, timeout=timeout, allow_private=allow_private, retries=retries, insecure=args.insecure)

    target_url, site_root = normalize_url(args.url)
    ua = BOT_UA if args.ua == "bot" else BROWSER_UA
    keywords = [k.strip() for k in args.keyword.split(",") if k.strip()][:5]

    fetch_home = do_fetch(target_url, ua=ua, timeout=args.timeout, allow_private=args.allow_private)
    if not fetch_home["ok"]:
        # 只允许换 --ua bot 复测一次，不硬刷
        alt = BOT_UA if args.ua == "browser" else BROWSER_UA
        fetch_home2 = do_fetch(target_url, ua=alt, timeout=args.timeout, allow_private=args.allow_private)
        if fetch_home2["ok"]:
            fetch_home = fetch_home2
        else:
            home_url, root = target_url, site_root
            market = args.market or infer_market(target_url, "")
            p = PageParser()
            home = analyze_page(p, home_url, keywords, market)
            ctx = {
                "market": market, "keywords": keywords, "home": home, "home_parsed": p,
                "home_url": home_url, "site_root": root, "fetch_home": fetch_home,
                "robots": {"ok": False, "status": None, "body": ""}, "has_robots": False,
                "robots_parsed": {"directives": {}, "sitemaps": [], "content_signal": []},
                "sitemap_ok": False, "sitemap_waf": False, "sitemap_status": None,
                "sitemap_urls": [], "chain": [], "platform_chains": [], "pages": [],
                "trust_pages": [], "ai_declarations": [], "http_upgrade": "未检测",
            }
            result = evaluate(ctx, reqs)
            for item in result["items"].values():
                if item["mode"] == "rule":
                    item["status"] = "unable"
                    item["evidence"] = "首页抓取失败：" + (fetch_home["error"] or f"HTTP {fetch_home['status']}") + "；未拿到数据，不是做得差"
                    item["score"] = 0
            summary = compute_score(result, home, "auto")
            report = {
                "rules_version": RULES_VERSION, "date": time.strftime("%Y-%m-%d"),
                "domain": urllib.parse.urlparse(target_url).netloc.lower(),
                "target_url": target_url, "count_expected": 78,
                "summary": summary, "items": list(result["items"].values()),
                "fix_list": build_fix_list(result), "context": serializable_context(ctx),
            }
            if args.snapshot:
                print(render_snapshot(report))
                return 0
            if args.output:
                Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            if args.markdown:
                Path(args.markdown).write_text(render_markdown(report), encoding="utf-8")
            print(render_snapshot(report))
            return 0

    home_url = fetch_home["final_url"]
    parsed_url = urllib.parse.urlparse(home_url)
    site_root = f"{parsed_url.scheme}://{parsed_url.netloc}/"
    home_parsed = parse_html(fetch_home["body"])
    market = args.market or infer_market(home_url, home_parsed.lang)
    home = analyze_page(home_parsed, home_url, keywords, market)

    # 门槛文件
    robots_url = urllib.parse.urljoin(site_root, "robots.txt")
    r_robots = do_fetch(robots_url, ua=ua, timeout=args.timeout, allow_private=args.allow_private)
    has_robots = r_robots["ok"] and r_robots["status"] == 200
    rp = parse_robots(r_robots["body"] if has_robots else "")
    sitemap_url = (rp["sitemaps"][0] if rp["sitemaps"] else urllib.parse.urljoin(site_root, "sitemap.xml"))
    r_sitemap = do_fetch(sitemap_url, ua=ua, timeout=args.timeout, allow_private=args.allow_private)
    sitemap_urls = parse_sitemap_urls(r_sitemap["body"]) if r_sitemap["ok"] else []
    time.sleep(0.5)

    ai_declarations = []
    if rp["content_signal"]:
        ai_declarations.append("Content-Signal: " + rp["content_signal"][0])
    for fname in ("llms.txt", "ai.txt"):
        r = do_fetch(urllib.parse.urljoin(site_root, fname), ua=ua, timeout=args.timeout, allow_private=args.allow_private)
        if r["ok"] and r["status"] == 200 and len(r["body"].strip()) > 20:
            ai_declarations.append(f"/{fname} ({len(r['body'])}B)")
        time.sleep(0.5)

    # HTTP 升级检查（仅对公网 http 站点）
    http_upgrade = "不适用（已是 HTTPS）"
    if parsed_url.scheme == "http" and not args.allow_private:
        r_http = do_fetch("http://" + parsed_url.netloc + "/", ua=ua, timeout=args.timeout, allow_private=False)
        http_upgrade = f"HTTP 根路径 HTTP {r_http['status']} → {r_http['final_url']}"

    # 抽样页与信任页
    sample_urls = discover_pages(home_parsed, home_url, sitemap_urls, min(50, max(1, args.sample_limit)))
    pages = [home]
    trust_pages = []
    for u in sample_urls:
        r = do_fetch(u, ua=ua, timeout=args.timeout, allow_private=args.allow_private)
        time.sleep(0.5)
        if not r["ok"]:
            continue
        p = parse_html(r["body"])
        pa = analyze_page(p, r["final_url"], keywords, market)
        pages.append(pa)
        if TRUST_PAGE_RX.search(u):
            trust_pages.append({"url": r["final_url"], "status": r["status"], "words": pa["word_total"]})
        if len(pages) >= min(50, max(1, args.sample_limit)):
            break

    chains = platform_chain_results(market, rp, has_robots)
    ctx = {
        "market": market, "keywords": keywords, "home": home, "home_parsed": home_parsed,
        "home_url": home_url, "site_root": site_root, "fetch_home": fetch_home,
        "robots": {"ok": r_robots["ok"], "status": r_robots["status"], "body": r_robots["body"][:4000]},
        "has_robots": has_robots, "robots_parsed": rp,
        "sitemap_ok": r_sitemap["ok"] and r_sitemap["status"] == 200,
        "sitemap_waf": r_sitemap["waf_blocked"], "sitemap_status": r_sitemap["status"],
        "sitemap_urls": sitemap_urls,
        "chain": fetch_home["chain"], "platform_chains": chains,
        "pages": pages, "trust_pages": trust_pages, "ai_declarations": ai_declarations,
        "http_upgrade": http_upgrade,
    }
    result = evaluate(ctx, reqs)
    keyword_mode = "auto" if home["auto_keyword"] else "user"
    summary = compute_score(result, home, keyword_mode)
    diff = None
    if args.compare:
        prev = json.loads(Path(args.compare).read_text(encoding="utf-8"))
        diff = diff_reports(prev, {"items": list(result["items"].values())})

    report = {
        "rules_version": RULES_VERSION,
        "date": time.strftime("%Y-%m-%d"),
        "domain": parsed_url.netloc.lower(),
        "target_url": target_url,
        "count_expected": 78,
        "summary": summary,
        "items": list(result["items"].values()),
        "fix_list": build_fix_list(result),
        "context": serializable_context(ctx),
        "paragraph_top5": ctx.get("paragraph_top5", []),
        "paragraph_bottom5": ctx.get("paragraph_bottom5", []),
        "schema_prescription": ctx.get("schema_prescription", ""),
        "diff": diff,
    }
    if args.output:
        Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.markdown:
        Path(args.markdown).write_text(render_markdown(report), encoding="utf-8")
    if args.ai_bundle:
        bundle = {
            "rules_version": RULES_VERSION, "domain": report["domain"],
            "target_url": target_url, "market": market,
            "ai_items": ctx["bundle"], "sample_text": ctx["sample_text"][:12000],
            "paragraph_top5": report["paragraph_top5"],
            "paragraph_bottom5": report["paragraph_bottom5"],
            "platform_chains": chains,
            "instruction": "请逐项读证据包并按 references/checks.md 判 mode=ai 项；证据不足保持 unknown，不把 unknown 算成 pass。",
        }
        Path(args.ai_bundle).write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.snapshot:
        print(render_snapshot(report))
    else:
        print(render_snapshot(report))
        if args.output:
            print(f"JSON 报告：{args.output}")
        if args.markdown:
            print(f"Markdown 报告：{args.markdown}")
        if args.ai_bundle:
            print(f"AI 证据包：{args.ai_bundle}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print("体检失败：" + str(exc), file=sys.stderr)
        sys.exit(2)
