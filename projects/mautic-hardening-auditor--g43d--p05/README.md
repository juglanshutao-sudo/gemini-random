# Mautic 离线安全配置审计器 (CVE-2026-4776 / CVE-2026-115196)

- **批次 / 槽位**: `20270101-g43d` / `P05`
- **类别**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **入口**: `src/cli.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
针对 Mautic 自托管部署的离线 Docker Compose 与 .env 安全配置审计工具，覆盖 CVE-2026-4776（API 联系人过滤 SQL 注入）与 CVE-2026-115196 版本基线、API Basic Auth、Debug 与数据库公网暴露检查，输出 JSON 与 SARIF 2.1.0。

## 核心机制与 V2 关键结论
V2 修复列表型 compose environment 引号解析缺陷（- KEY="true"）、实现 compose 内联环境与 .env 同等审计、识别 @sha256 不可变摘要镜像避免误报、补齐 CLI 缺失目录非零退出码及 SARIF 数值型 security-severity。

## 真实需求证据
- https://github.com/advisories/GHSA-fcmw-wx57-9p75
- https://nvd.nist.gov/vuln/detail/CVE-2026-4776
- https://nvd.nist.gov/vuln/detail/CVE-2026-115196

## 参照项目与差距分析
- https://github.com/mautic/mautic
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R4 Security Auditor QA)
- **整改摘要**: R4 发现 compose 列表型环境变量引号解析漏报、@sha256 摘要误报 IMG-001、缺失目录静默退出 0 及 SARIF security-severity 非数值格式。V2 全部修复并新增内联环境/摘要/CLI 单测。
- **视觉检查**: `not_applicable_cli_tool`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
