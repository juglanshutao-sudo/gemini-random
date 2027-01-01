# Kopia 自托管加密备份服务（repository/server JSON）安全审计器

- **项目编号**: `kopia-json-backup-sec-auditor--gem105c2--p07`
- **批次**: `20270102-gem-105c2`（槽位 `P07`）
- **分类**: C · 安全配置审计与协议调试
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

Kopia JSON 配置离线安全审计器（KP-000 至 KP-007），覆盖 TLS 校验、IPv4/IPv6 通配监听、Actions RCE 面、仓库明文加密、硬编码云存储凭证与 Web UI 认证；V3 补齐 HTML 非对象根节点防护与 [::] IPv6 通配监听检测。

## 真实需求证据

自托管备份系统 Kopia 在 Server/Repository JSON 配置中存在 insecureSkipVerify、disableTLS、公网监听无证书（含 IPv6 [::]）、enableActions 任意命令执行、encryption=NONE 与明文硬编码存储密钥等高危风险（对应 Kopia 官方 Server 安全文档）。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 B（NEEDS_FIX）：指出 HTML 端对 JSON 根节点 null 会抛异常、对 [] 静默通过（未返回 KP-000）；双端 KP-003 未检测 IPv6 通配监听 [::]:51515。
4. **V3**: HTML 端增加非对象/数组根节点守卫返回 KP-000；双端 KP-003 增加 [::] 前缀检测；Python 4/4 单测与 Node VM 双端一致性验证通过。

## 权威参照（≥ 3 项）

- [Kopia Official Documentation — Repository Server & Security](https://kopia.io/docs/repository-server/)
- [Kopia Official Documentation — Snapshot Actions Security Risks](https://kopia.io/docs/advanced/actions/)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
