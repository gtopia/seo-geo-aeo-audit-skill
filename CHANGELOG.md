# 更新日志

本项目的重要变更记录如下。版本发布说明由 `.github/workflows/release.yml` 按 commit 信息自动生成，并同步摘录本文件的版本要点。

## 1.0.0（2026-12-27）

### 新增

- 九大类共 78 项 `SGA-*` 检查清单，以 `references/checks.md` 为单一事实源，附评分、封顶与完整性门禁。
- 零依赖 Python 规则引擎 `scripts/audit_site.py`：首页可达性、双 Tier 爬虫表、五条平台链路、robots/sitemap、TDK、标题层级、词量、1–5 词密度榜、主题聚焦与封顶、链接与图片、JSON-LD 语法校验、段落可引用性 Top/Bottom、AI 证据包导出（`--ai-bundle`）、复检对比（`--compare`）与 60 秒快照（`--snapshot`）。
- 核心 `SKILL.md`：运行纪律、问题路由、7 个招式、5 个心智模型、启发式、常见误读、术语表、案例索引、张力与边界声明。
- 参考资料集：方法论、双市场爬虫表、JSON-LD 处方、报告模板、案例库（8 张案例卡）、术语表、调用提示词。
- 本地测试样例（`examples/make_fixtures.py` 生成合规站与阻断薄站）与机检脚本 `scripts/quality_check.py`。
- 中英文文档（`README.md`、`README_EN.md`）、MIT `LICENSE`、`.gitignore`、`CONTRIBUTING.md`、`VERIFICATION.md` 与 GitHub Actions CI；README 含 skills.sh 徽标与正式仓库地址 `https://github.com/gtopia/seo-geo-aeo-audit-skill`。
- 自动化发布：`.github/workflows/release.yml` 与 `scripts/generate_release_notes.py`，按 commit 信息归类生成 Release Notes（兼容 Conventional Commits、自由格式英文与中文提交），支持稳定版本标签触发与手动刷新，不依赖 npm 或第三方包。

### 修复

- 修复 `scripts/audit_site.py` 在 Python 3.11 下因 f-string 表达式含正则反斜杠导致的 `SyntaxError`（CI 失败）；在 CI 前置编译门禁并升级至 `actions/checkout@v5`、`actions/setup-python@v6`。

### 文档

- `references/glossary.md` 拆分为「核心术语」与「常见缩写」，补全 JSON-LD、TDK、TLD、Tier、UA、SSR/SSG/CSR、GSC/Bing WMT、WAF、OG、NAP、canonical、HTTP/HTTPS。

### 验证

- `python3 scripts/quality_check.py`：`0 ✗ / 0 !`。
- 合规样例站 86.5 分（57/78 覆盖、无 P0）；阻断薄站 13.9 分（4 项 P0、5 条平台链路阻断）；复检 `diff` 正确识别已修复项；公网站点冒烟通过。
