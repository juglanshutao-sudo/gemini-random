# MISP 威胁情报平台离线安全审计器 (CVE-2026-39962)

- **批次 / 槽位**: `20270101-g43d` / `P07`
- **类别**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **入口**: `src/cli.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
针对 MISP 自托管威胁情报平台的离线配置审计器，核验 CVE-2026-39962（ApacheAuthenticate.php LDAP 注入，修复于 2.5.36）、LDAP 认证暴露面、CakePHP 调试等级、弱口令与 Redis/DB 公网绑定。

## 核心机制与 V2 关键结论
V2 补齐 compose 内联 environment 审计对等性、引入 ipaddress 完整回环段（127.0.0.0/8 与 ::1）识别、增强低熵口令检测并规范 SARIF 2.1.0 数值严重度与 POSIX 路径。

## 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-39962

## 参照项目与差距分析
- https://github.com/MISP/MISP
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R4 Security Auditor QA)
- **整改摘要**: R4 指出 compose 内联环境漏检、postgres 分类缺失及 CLI 缺失目录退出码问题。V2 全部修复并补齐自动化测试。
- **视觉检查**: `not_applicable_cli_tool`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
