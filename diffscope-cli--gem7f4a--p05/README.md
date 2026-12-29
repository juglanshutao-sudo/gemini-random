# DiffScope (`P05`)

- **项目编号**：`diffscope-cli--gem7f4a--p05`
- **类别**：C · 实用独立软件
- **当前状态**：`已完成`（阶段 `V3`，独立评审数 `1`）

## 项目简介

Multi-format semantic structural diff & breaking-change auditor for JSON, OpenAPI, CSV, and SQLite schemas with CI exit codes (0/1/2) and interactive HTML audit reports.

## 真实需求依据

CI/CD pipelines and backend teams routinely break downstream clients when JSON payloads, OpenAPI specs, CSV feeds, or SQLite schemas change silently (column drops, nullable->NOT NULL, required param additions, key renames). Existing tools are single-format (oasdiff for OpenAPI only, jd for JSON only, daff for CSV only).

## 优秀参照与差距对比

- **oasdiff** (https://github.com/Tufin/oasdiff): Full OpenAPI $ref/YAML support vs our zero-dependency Python JSON/OpenAPI/CSV/SQLite auditor
- **jd (JSON diff)** (https://github.com/josephburnett/jd): RFC 6902 patch generation vs our severity-classified breaking-change audit + rename detection
- **daff** (https://github.com/paulfitz/daff): LCS row alignment vs our primary-key & schema breaking-change audit

## V0—V3 实质迭代记录

- **V0**: Verify recursive JSON/OpenAPI/CSV/SQLite structural diffing and severity classification — Implemented diffscope.py core diff engines and CLI *(验证：4 initial unit tests passed (0.005s))*
- **V1**: Add interactive HTML filterable audit report and CI --fail-on-breaking exit code 2 — Added render_html_report and JSON/HTML export flags *(验证：End-to-end SQLite CLI test exited 2 and generated valid HTML/JSON)*
- **V2**: Fix all 7 edge-case bugs found by Independent Reviewer #1 — Fixed header-only CSV fieldnames, duplicate/None PK handling, --format openapi override, OpenAPI boolean required: false->true, parameter alignment by (in,name), k_sim>=0.50 floor, SQLite PK/FK/DEFAULT/index-body diffing, and pre-escape HTML truncation *(验证：5 unit tests including all V2 regression cases passed (0.004s))*
- **V3**: Align OpenAPI integer->number widening consistency and tooltip inspection for truncated HTML cells — Unified widening warning semantics and added full-value hover tooltips in HTML report *(验证：All 5 unit tests pass cleanly)*

## 独立评审闭环摘要

Independent Reviewer #1 identified 7 real edge-case bugs; all 7 fixed and covered by regression unit tests.
