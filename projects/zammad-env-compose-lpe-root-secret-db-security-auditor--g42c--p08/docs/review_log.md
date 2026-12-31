# 独立对抗评审与 V0–V3 迭代日志 (20270101-g42c / P08)

- **评审覆盖**：1 independent reviewer (R4 Security Auditor Reviewer)
- **视觉检查状态**：`not_applicable_cli_tool`
- **自动化测试状态**：`tests_passed = true`

## 参照项目与差距分析

- https://zammad.com/en/advisories/cve-2026-102489-cve-2026-102490
- https://github.com/advisories/ghsa-hgff-g8g3-4xr8
- https://github.com/scipy/scipy

## 评审发现与 V2 整改闭环

R4 复现了 user/privileged 行内注释绕过、zammad-postgresql 漏报 DB 规则与 6.5.5 误报 CRITICAL。V2 精准拆分版本分层并修复全部解析与 SARIF 缺陷，vulnerable 退出码 2、hardened 退出码 0。

## V0–V3 里程碑记录

1. **V0**：在 `lab/coordination` 分支登记槽位 `P08` 并核对历史 640 个既有项目目录零重复。
2. **V1**：完成核心源码、测试套件（及基准实验/交互界面/CLI），全部通过自动化验证。
3. **V2**：依据独立对抗评审意见完成 P0/P1/P2 缺陷整改、补充回归测试并完成基准复跑与图表真实视觉复验。
4. **V3**：补齐 `project.json`、`README.md` 与 `docs/review_log.md`，合并至 `main` 并重建全量作品目录。
