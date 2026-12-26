# 出厂验证报告 · seo-geo-aeo-audit-skill

> 记录本 Skill 的验证方法、实测结果与已知局限。所有结论均为内部体检口径，不代表搜索引擎或 AI 平台评分。

## 结构与脚本实测

| 检查 | 方法 | 结果 |
|---|---|---|
| 必备件与公开信息 hygiene | `python3 scripts/quality_check.py` | 0 ✗ / 0 ! |
| 78 项清单 | 从 `references/checks.md` 单一事实源解析 | 78 个唯一 `SGA-*` ID，无遗漏无重复；60 个 `mode=rule` 项均由引擎显式落判定 |
| 规则引擎（合规样例站） | `examples/make_fixtures.py` 生成 `healthy-site` 本地 HTTP 服务，关键词「企业建站」 | HTTP 200、抽样 5 页、正文 670 字/词、聚焦度 90.0%、总分 86.5（良好）、评估覆盖 57/78（73.1%）、无 P0 阻断、段落可引用性均值 61.5/100 |
| 规则引擎（阻断薄站） | `blocked-site` 本地 HTTP 服务 | 正文 2 字/词、`robots.txt` 全站封禁、meta robots 含 `noindex, noai`；4 项 P0（CRAWL-02/03/04、GEO-01）、5 条平台链路阻断、总分 13.9（待整改） |
| 复检 diff | `--compare blocked.json` 对比合规站报告 | 正确识别 `SGA-CRAWL-02/03/04/05/06/09` 等多项 `fixed` |
| 公网站点冒烟 | `https://example.com --market global --keyword "Example Domain"` | 正常完成 52/78 项评估，无脚本异常；正文 25 字/词、无 H1，判定与页面实际结构一致 |

## 口径与诚实性验证

- 合规站 AEO 维度得分率 100.0% 时，报告同步显示「已检 6/9 项」，避免只检到部分项却显示全绿。
- 阻断薄站中 `unknown` 与 `unable` 项不计入分母，覆盖率 56.4%，顶部出现 P0 阻断横幅。
- `paragraph_top5` 与 `paragraph_bottom5` 不重叠；段落不足 10 个时 Bottom 组只列剩余段落。
- 中文 1 字密度榜过滤高频虚词，避免「的/与/了」霸榜；1–5 词密度榜与主题聚焦封顶联动。

## 已知局限（诚实申报）

- 规则引擎只发 GET 请求，不做 JS 渲染、不测点击弹窗与表单交互、不验证 POST-only 页面；内容默认抽样 5 页，上限 50 页。
- 遇到 403 / 429 / 验证码 / WAF 挑战时停手并标 `unable`，不硬刷；此时 robots 与内容结论均不可靠，需人工复核。
- 企业代理或 MITM 环境下 TLS 证书校验可能失败，需显式传 `--insecure`；默认保持证书校验开启。
- 语义判读由 Agent 按 `--ai-bundle` 完成，跨模型/跨次可能波动；复检进度以规则实测项为准。
- 词量、密度、聚焦度、段落长度与封顶线均为行业经验内部口径，不是搜索引擎官方门槛。
- 未接入 GSC / Bing WMT 或未做指定查询的模型复测时，`SGA-AUTH-08`、`SGA-AEO-08`、`SGA-GEO-09`、`SGA-GEO-10` 保持 `unknown`，不显示任何性能指标。
- 本工具不保证排名、推荐、引用或流量；规则版本不同的两次诊断不做总分对比。
