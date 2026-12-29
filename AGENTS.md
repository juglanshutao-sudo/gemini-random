# Gemini Random 自主研发实验室 — 仓库规则 (AGENTS.md)

- **目标仓库**: `juglanshutao-sudo/gemini-random`（私有，独立于 `codex-random`）。
- **核心规范**: 根目录 `Gemini_自主研发实验室_项目说明书_v1.md`（继承 `codex-random` v4.1 研发、迭代、评审与交付标准，应用 Gemini Random 独立覆盖条款）。
- **项目隔离**: 每个项目位于独立根目录 `<slug>--<batch-short>--pNN/`，严禁子目录嵌套 `git init`，严禁跨项目暗依赖。
- **元数据与派生索引**: 每项目维护 `project.json`、`README.md`、`docs/`、`evidence/`。根 `README.md`、`_lab/catalog/index.json` 与 `_lab/catalog/index.html` 由 `_lab/scripts/build_catalog.py` 确定性生成。
- **多会话协调**: 统一使用 `lab/coordination` 分支的 `registry/<batch_id>/P01.json`—`P16.json` 进行选题登记与避重；无远端写权限时诚实标记 `coordination_pending`。
- **迭代与评审**: 每项目落实 V0–V3 实质迭代；普通项目 ≥1 名独立评审，探索项目 ≥3 名独立评审；禁止伪造运行、截图、评审或远端推送结果。
