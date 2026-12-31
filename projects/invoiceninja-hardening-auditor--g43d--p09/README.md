# Invoice Ninja 离线安全配置审计器 (CVE-2026-82030 / CVE-2026-153758)

- **批次 / 槽位**: `20270101-g43d` / `P09`
- **类别**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **入口**: `src/cli.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
针对 Invoice Ninja v5 自托管账单系统的离线安全审计器，重点识别 CVE-2026-82030（/api/v1/oauth_login 绕过 2FA，CVSS 9.1，影响至 5.14.3）OAuth 配置暴露面与 CVE-2026-153758 权限提升风险、Laravel APP_DEBUG、REQUIRE_HTTPS 与 APP_KEY 强度。

## 核心机制与 V2 关键结论
V2 统一规则与 CVE 归属映射、打通 compose 内联环境扫描、支持不可变摘要镜像识别并修复 CLI 不存在目录静默退出 0 的缺陷。

## 真实需求证据
- https://blog.ostorlab.co/invoice-ninja-2fa-bypass-cve-2026-82030.html
- https://www.cve.org/CVERecord?id=CVE-2026-153758

## 参照项目与差距分析
- https://github.com/invoiceninja/invoiceninja
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R4 Security Auditor QA)
- **整改摘要**: R4 指出 IN-CVE-2026-153758 规则的 cve 字段混标与 compose 内联环境漏检。V2 全部修复并验证 SARIF 2.1.0 输出。
- **视觉检查**: `not_applicable_cli_tool`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
