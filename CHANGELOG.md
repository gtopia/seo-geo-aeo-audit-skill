# 更新日志

本项目的重要变更记录如下。

## 1.0.0（2026-12-26）

### 新增

- 九大类共 78 项 `SGA-*` 检查清单，以 `references/checks.md` 为单一事实源，附评分、封顶与完整性门禁。
- 零依赖 Python 规则引擎 `scripts/audit_site.py`：首页可达性、双 Tier 爬虫表、五条平台链路、robots/sitemap、TDK、标题层级、词量、1–5 词密度榜、主题聚焦与封顶、链接与图片、JSON-LD 语法校验、段落可引用性 Top/Bottom、AI 证据包导出（`--ai-bundle`）、复检对比（`--compare`）与 60 秒快照（`--snapshot`）。
- 核心 `SKILL.md`：运行纪律、问题路由、7 个招式、5 个心智模型、启发式、常见误读、术语表、案例索引、张力与边界声明。
- 参考资料集：方法论、双市场爬虫表、JSON-LD 处方、报告模板、案例库（8 张案例卡）、术语表、调用提示词。
- 本地测试样例（`examples/make_fixtures.py` 生成合规站与阻断薄站）与机检脚本 `scripts/quality_check.py`。
- 中英文文档（`README.md`、`README_EN.md`）、MIT `LICENSE`、`.gitignore`、`CONTRIBUTING.md`、`VERIFICATION.md` 与 GitHub Actions CI。
