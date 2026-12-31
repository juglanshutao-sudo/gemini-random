# Kanboard 部署配置离线安全审计器 (CVE-2026-21881 / CVE-2026-25924 / CVE-2026-24885 / CVE-2026-33058)

- **批次 / 槽位**: `20261231-g38b` / `P08`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 简介
面向自托管 Kanboard Compose 与 .env 的离线安全审计器，覆盖 2026 年四大高危漏洞（代理鉴权绕过 <1.2.49、RCE/CSRF <1.2.50、DB 导出 <1.2.51）、危险 REVERSE_PROXY_AUTH/PLUGIN_INSTALLER 配置与公网暴露，支持 SARIF 2.1.0。

## 核心机制与 V2 整改实测
V2 修复 KANB-005 对通配 CIDR 0.0.0.0/0、::/0 及布尔值 "on"/"yes" 的绕过漏洞，并同步共享引擎的引号/预发布/顺序弱口令/旁路过滤修复。

## 参照项目与差距分析
- https://github.com/kanboard/kanboard
- https://www.sentinelone.com/vulnerability-database/cve-2026-21881/
- https://nvd.nist.gov/vuln/search?resultType=records&cpeFilterMode=cpe&cpeName=cpe:2.3:a:kanboard:kanboard:1.0.32:beta0:*:*:*:*:*:*

**差距分析**: Kanboard 官方文档仅文字提醒反向代理头风险，缺少在 CI 阶段自动拦截版本漏洞与不安全代理/插件开关的离线工具；本审计器提供开箱即用的 SARIF 检查。

## 真实需求证据
- https://www.sentinelone.com/vulnerability-database/cve-2026-21881/
- https://nvd.nist.gov/vuln/search?resultType=records&cpeFilterMode=cpe&cpeName=cpe:2.3:a:kanboard:kanboard:1.0.32:beta0:*:*:*:*:*:*

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R4 Red-Team Security)
- **视觉检查**: `not_applicable_cli_tool`
- **结论**: R4 发现 KANB-005 仅检查 true/1 未拦截 "on"，且 TRUSTED_PROXY_IPS=0.0.0.0/0 可绕过代理鉴权告警。V2 全部封堵并通过红队单测与 SARIF 复验。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
