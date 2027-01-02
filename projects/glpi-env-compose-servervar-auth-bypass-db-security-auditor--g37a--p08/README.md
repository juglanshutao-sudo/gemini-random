# GLPI 自托管部署离线安全审计器 (CVE-2026-133468 认证绕过 / DB 暴露 / Debug)

- **批次 / 槽位**: `20261231-g37a` / `P08`
- **类别**: `C`（探索研发：`False`，真实需求：`True`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 项目简介
针对 GLPI IT 运维与资产平台高危漏洞 CVE-2026-133468（影响 0.71–11.0.11 及 12.0.0 服务端变量认证绕过），离线审计 Compose 与环境变量中的双分支受影响版本区间、高危代理认证头、弱数据库口令与公网端口暴露。

## 核心机制与 V2 整改亮点
V2 支持 compose.yaml/env_file/流式 YAML、${TAG} 镜像变量展开、11.0.12-rc.1/12.0.1-rc.1 预发布版本判定、高熵与未解析 ${VAR} 口令检测以及 SARIF 2.1.0 rules 元数据。

## 参照项目与差距分析
- https://nvd.nist.gov/vuln/detail/CVE-2026-133468?ref=blog.lamedusegroup.com
- https://www.security-next.com/194827
- https://github.com/grokability/snipe-it

**差距分析**：CVE-2026-133468 同时波及 11.x 与 12.0.0 两条主线版本；本审计器内置双分支精确区间判定与离线配置审计，便于运维团队批量排查存量部署。

## 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-133468?ref=blog.lamedusegroup.com
- https://www.security-next.com/194827

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Red-Team)
- **评审摘要**：R4 发现 compose.yaml 遗漏、env_file 未加载、未解析 ${VAR} 绕过弱口令检测与边车服务误报。V2 全部修复并通过红队回归测试。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
