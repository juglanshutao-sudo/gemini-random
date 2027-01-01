# SLSA Provenance v1.0 (in-toto Statement) 供应链溯源离线安全调试器

- **项目编号**: `slsa-prov-v1-attestation-sec-debugger--gem105c2--p08`
- **批次**: `20270102-gem-105c2`（槽位 `P08`）
- **分类**: C · 安全配置审计与协议调试
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

离线校验 in-toto Statement v1 + SLSA Provenance v1.0 的 Python + HTML 双端调试器（SLSA-000 至 SLSA-010）；V3 修复混用无时区与带时区时间戳触发 TypeError 的隐患，并对齐 HTML 端根节点、predicate 类型、URL 校验与 RFC3339 时区检查。

## 真实需求证据

软件供应链安全实践中，CI/CD 生成的 SLSA Provenance v1.0 证明常出现旧版 Statement/Predicate、弱摘要（md5/sha1）、未锁定 commit SHA 的可变依赖、非 HTTPS 构建器 ID 与时间戳时区/倒挂缺陷（对应 SLSA v1.0 规范与 OpenSSF 供应链最佳实践）。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 B（NEEDS_FIX）：指出 Python 端混用 naive 与 aware 时间戳会在 t1 < t0 时抛出 TypeError 崩溃；HTML 端缺少根节点非对象守卫、SLSA-005、URL 严格校验与 SLSA-010 时间戳格式校验。
4. **V3**: Python 端显式检查 tzinfo 缺失并上报 SLSA-010 避免 TypeError；HTML 端全面补齐根节点/predicate/数组守卫、new URL() 校验与 RFC3339 时区检查；Python 4/4 单测与 Node VM 验证通过。

## 权威参照（≥ 3 项）

- [SLSA Specification v1.0 — Provenance Format](https://slsa.dev/spec/v1.0/provenance)
- [in-toto Attestation Framework — Statement v1 Specification](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md)
- [RFC 3339 — Date and Time on the Internet: Timestamps](https://datatracker.ietf.org/doc/html/rfc3339)
