# PrestaShop 离线安全配置审计器 (CVE-2026-129957 / CVE-2026-54159)

- **批次 / 槽位**: `20270101-g43d` / `P06`
- **类别**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **入口**: `src/cli.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
针对 PrestaShop 8.x/9.x 自托管商城的离线配置安全审计器，核验 CVE-2026-129957（后台归档导入路径穿越 RCE，修复于 8.2.9/9.2.1）与 CVE-2026-54159（ps_facetedsearch <4.0.4 PHP 反序列化 RCE）、SSL、DEV_MODE 与后台目录可预测性。

## 核心机制与 V2 关键结论
V2 统一 .env 与 compose 内联 environment 规则执行、支持双分支版本阈值（8.2.9/9.2.1）与两段版本号解析、识别 @sha256 不可变镜像并输出符合 GitHub Code Scanning 规范的 SARIF 2.1.0。

## 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-129957
- https://securelayer7.net/lab/cve-2026-54159-ps-facetedsearch-php-object-injection-rce

## 参照项目与差距分析
- https://github.com/PrestaShop/PrestaShop
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R4 Security Auditor QA)
- **整改摘要**: R4 指出 compose 内联环境未参与审计、两段版本 4.0 漏报及 CLI 缺失目录返回 0。V2 全部修复并验证 vulnerable/hardened/inline/digest 全用例通过。
- **视觉检查**: `not_applicable_cli_tool`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
