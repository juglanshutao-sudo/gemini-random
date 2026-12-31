# Homebox 离线配置与 Compose OIDC 邮箱鉴权绕过审计器 (CVE-2026-144598)

- **批次与槽位**：`20261231-g34x` / `P09`
- **分类**：`C`（真实需求实用工具）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/auditor.py`

## 项目概述
面向开源家庭物品清单系统 Homebox 的离线配置与 Compose 安全审计器，针对 CVE-2026-144598 (GHSA-jf9c-vqg3-xp7v) 实现跨文件（.env + docker-compose.yml）OIDC 邮箱自动关联鉴权绕过组合检测与版本基线核查。

## 核心机制与 V2 整改亮点
V2 实现跨文件配置合并与 OIDC 开关关联（防止 HBOX_OIDC_ENABLED 与 HBOX_OPTIONS_ALLOW_REGISTRATION 分散在不同文件导致漏报），并完善 YAML 注释与镜像摘要解析。

> **实测结论**：跨 .env 与 docker-compose.yml 合并检测 OIDC 邮箱接管组合风险，精准覆盖 CVE-2026-144598。

## 真实需求与漏洞证据
- https://github.com/advisories/GHSA-jf9c-vqg3-xp7v
- https://nvd.nist.gov/vuln/detail/CVE-2026-144598

## 参考项目与差距分析
- https://github.com/advisories/GHSA-jf9c-vqg3-xp7v
- https://nvd.nist.gov/vuln/detail/CVE-2026-144598
- https://github.com/sysadminsmedia/homebox

**差距分析**：Homebox 的 OIDC 配置常拆散在 .env 与 docker-compose.yml 两处，单文件正则检查极易漏报跨文件组合鉴权绕过风险。本工具在合并配置视图上执行组合策略审计。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
