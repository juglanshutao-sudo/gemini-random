# Zot OCI 容器镜像仓库 `config.json` 离线安全配置审计器

- **项目编号**：`zot-json-oci-registry-sec-auditor--gem88k3--p07`
- **所属批次**：`20270101-gem-88k3` (`P07`)
- **类别**：C — 离线安全配置审计与协议调试工具
- **入口文件**：`audit_zot.py`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目摘要

面向 CNCF 沙箱项目 Zot OCI Registry 的零依赖离线 JSON 安全审计器，覆盖 ZOT-001 至 ZOT-010 共 10 条供应链加固规则（非回环明文 HTTP、有效认证后端校验、anonymousPolicy 匿名写删、HTTP 限流、GC 与 fsync、Trivy CVE 扫描、Cosign/Notation 镜像签名验证及上游 sync 明文/禁用 tlsVerify）。自测全通过（10/10 检出，加固样例 100 分）。

## 真实需求证据

真实需求证据：容器平台团队在自建 Zot OCI 私有镜像仓库时，容易因 anonymousPolicy 误授 create/update、关闭 CVE/Cosign 扩展或上游同步关闭 tlsVerify 而引入供应链投毒风险，需要轻量级 CI 离线配置门禁。

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据安全评审意见完成 V3 修复：增加 JSON 解析与根节点类型校验；ZOT-001 剥离 IPv6 方括号防止误报 [::1]；ZOT-002 要求认证后端包含有效配置字段而非空字典 {}；ZOT-003/ZOT-009 改为大小写不敏感并移除 break 以报告全部违规仓库；ZOT-004 拦截 rate<=0；ZOT-005 兼容字符串 'false'。

## 权威参考（≥3）

- [Project Zot (CNCF) Official Documentation — Configuration Reference](https://zotregistry.dev/v2.1.0/admin-guide/admin-configuration/)
- [Project Zot Security Extensions — CVE Scanning & Cosign/Notation Trust](https://zotregistry.dev/v2.1.0/articles/authn-authz/)
- [NIST SP 800-190 — Application Container Security Guide](https://csrc.nist.gov/publications/detail/sp/800-190/final)
