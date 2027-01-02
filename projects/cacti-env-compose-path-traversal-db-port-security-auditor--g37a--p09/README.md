# Cacti 网络监控离线安全审计器 (CVE-2026-39899 未认证路径遍历 / DB / 端口)

- **批次 / 槽位**: `20261231-g37a` / `P09`
- **类别**: `C`（探索研发：`False`，真实需求：`True`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 项目简介
针对 Cacti 网络监控平台 CVE-2026-39899（<=1.2.30 package_import.php 未认证路径遍历，1.2.31 修复），离线审计 Compose 与 .env 配置中的受影响版本、默认/弱数据库凭据、明文初始化密钥与公网数据库端口暴露。

## 核心机制与 V2 整改亮点
V2 修复 semver_le 对 cacti:1.2.31-rc.1 预发布版的绕过漏洞，支持 compose.yaml、env_file、YAML 流式数组/映射、127.0.0.0/8 环回段识别与 SARIF 2.1.0 标准规则元数据。

## 参照项目与差距分析
- https://www.sentinelone.com/vulnerability-database/cve-2026-39899/
- https://nvd.nist.gov/vuln/search?resultType=records&keyword=Cacti
- https://github.com/matomo-org/matomo

**差距分析**：Cacti 历史部署常以容器+默认密码运行且缺少预上线静态检查；本工具将 CVE-2026-39899 版本门禁与数据库弱凭据/端口审计整合为单命令离线 CLI。

## 真实需求证据
- https://www.sentinelone.com/vulnerability-database/cve-2026-39899/
- https://nvd.nist.gov/vuln/search?resultType=records&keyword=Cacti

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Red-Team)
- **评审摘要**：R4 发现 cacti:1.2.31-rc.1 预发布镜像绕过、env_file 忽略与低熵 8 位重复口令漏报。V2 全部修复并通过红队回归与 SARIF 验证。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
