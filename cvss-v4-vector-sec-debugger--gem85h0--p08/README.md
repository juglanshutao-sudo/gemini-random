# CVSS v4.0 向量与 MacroVector (EQ1–EQ6) 离线调试器

- **项目编号**：`P08` / `cvss-v4-vector-sec-debugger--gem85h0--p08`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`C`（真实需求安全/工程工具）
- **入口文件**：`index.html`
- **独立评审数**：1

## 简介

纯前端 100% 离线 CVSS v4.0 Base 向量严格校验与 EQ1–EQ6 MacroVector 分类调试器，采用原型链安全的 Object.create(null) 映射、严格拒绝未知/非法指标键与值，并在界面明确标注离线数值评分为 MacroVector 查表的启发式近似。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 1 名独立评审审查并定位边界缺陷。
- **V3**：采纳 Reviewer-B 意见：将解析表改为 Object.create(null) 杜绝 toString/__proto__ 原型污染、严格拒绝未知键与多冒号畸形 token、并在界面清晰注明离线近似评分说明；Node VM 严格验证 PASS。

## 权威参照

- [FIRST.org — CVSS v4.0 Specification Document](https://www.first.org/cvss/v4.0/specification-document)
- [FIRST.org — CVSS v4.0 User Guide & MacroVectors](https://www.first.org/cvss/v4.0/user-guide)
- [FIRST.org — Official CVSS v4.0 Calculator Reference](https://www.first.org/cvss/calculator/4.0)
