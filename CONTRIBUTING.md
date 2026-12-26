# 贡献指南 · Contributing

欢迎提交 Issue 与 Pull Request，共同维护这份 SEO / GEO / AEO 体检 Skill。

## 贡献前须知

- 所有检查项以 `references/checks.md` 为**唯一事实源**；分值、阈值与封顶线属于内部经验口径，不得写成搜索引擎官方要求。
- 不接收绕过反爬、伪造引用、编造企业数据或刷排名的改动。
- 报告与 Skill 正文保持「不装懂」原则：证据不足标 `unknown`、没拿到数据标 `unable`，两者都不算 `pass`，也不进分母。
- 提交内容不要包含私有站点数据、账号信息或第三方非公开来源标识。

## 开发环境

无需安装第三方依赖，Python 3.9+ 即可：

```bash
python3 scripts/quality_check.py
```

机检覆盖：必备件、frontmatter 与触发语、篇幅与本机绝对路径、运行纪律与招式齐备度、78 项唯一 ID 完整性、规则引擎对 `mode=rule` 项的覆盖、双语 README 与公开信息 hygiene。有 `✗` 时退出码为 1。

## 端到端验证

```bash
# 生成合规站与阻断薄站样例到临时目录（不改动仓库内样例文件）
python3 examples/make_fixtures.py --out /tmp/sga-fixtures http://127.0.0.1:8766

# 在两个样例根目录分别起静态服务
python3 -m http.server 8766 --bind 127.0.0.1 --directory /tmp/sga-fixtures/healthy-site
python3 -m http.server 8767 --bind 127.0.0.1 --directory /tmp/sga-fixtures/blocked-site

# 运行规则引擎（在仓库根目录）
python3 scripts/audit_site.py --url http://127.0.0.1:8766 --allow-private \
  --keyword "企业建站" --output /tmp/healthy.json --markdown /tmp/healthy.md
python3 scripts/audit_site.py --url http://127.0.0.1:8767 --allow-private \
  --output /tmp/blocked.json --markdown /tmp/blocked.md
python3 scripts/audit_site.py --url http://127.0.0.1:8766 --allow-private \
  --compare /tmp/blocked.json --output /tmp/recheck.json
```

预期：合规站无 P0 阻断、主题聚焦与 Schema 项通过；阻断薄站触发 `SGA-CRAWL-03`、`SGA-CRAWL-04`、`SGA-GEO-01` 等 P0；复检 diff 正确识别已修复项。

## 常见改动怎么落点

| 改动 | 文件 |
|---|---|
| 新增/修改检查项、级别、判定方式、分值 | `references/checks.md`（唯一事实源，脚本自动解析）；保持 78 个唯一 ID |
| 调整爬虫表或平台链路映射 | `references/crawlers.md` 与 `scripts/audit_site.py` 的 `CRAWLER_TABLE` / `PLATFORM_CHAINS`，两处必须同步 |
| 调整评分、封顶、优先级或口径 | `references/methodology.md`，必要时同步 `SKILL.md` 的启发式 |
| 增加规则可测信号 | `scripts/audit_site.py`，并补充 `examples/make_fixtures.py` 的样例页 |
| 新增案例 | `references/casebook.md`，同时在 `SKILL.md`「案例索引」登记编号 |
| 修正官方规范链接 | `SKILL.md`「官方依据」 |

## PR 检查清单

- [ ] `python3 scripts/quality_check.py` 为 `0 ✗ / 0 !`
- [ ] 78 个 `SGA-*` ID 仍唯一且无遗漏，规则版本同步更新
- [ ] 新规则在样例站或你自建的本地测试站上验证过
- [ ] 改动了中文文档时，同步更新 `README_EN.md` 对应段落
- [ ] 所有官方引用指向一手规范页面，内部口径明确标注为「内部口径」
