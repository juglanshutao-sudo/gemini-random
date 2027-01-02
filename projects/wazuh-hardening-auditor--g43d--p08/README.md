# Wazuh SIEM 离线安全配置审计器 (CVE-2026-54084)

- **批次 / 槽位**: `20270101-g43d` / `P08`
- **类别**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **入口**: `src/cli.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
针对 Wazuh Manager/Indexer 容器部署的离线安全审计器，核验 CVE-2026-54084（4.0.0–4.14.6 Agent 注册空指针解引用 DoS，修复于 4.14.7）、CA 证书校验开关、authd 口令认证、1515 注册端口与 OpenSearch 9200 暴露风险。

## 核心机制与 V2 关键结论
V2 实现 .env 与 compose 内联环境双重审计、识别 @sha256 摘要固定镜像、新增 CLI 目录存在性校验与 SARIF 2.1.0 数值评分输出。

## 真实需求证据
- https://www.sentinelone.com/vulnerability-database/cve-2026-54084/

## 参照项目与差距分析
- https://github.com/wazuh/wazuh
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R4 Security Auditor QA)
- **整改摘要**: R4 指出 compose 内联环境变量未扫描、弱口令规则可被纯数字/重复字符绕过。V2 全部加固并通过回归测试。
- **视觉检查**: `not_applicable_cli_tool`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
