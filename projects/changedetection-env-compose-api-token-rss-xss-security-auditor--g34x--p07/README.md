# changedetection.io 离线配置与 Compose 令牌/RSS-XSS 审计器 (CVE-2026-71204 / 27645)

- **批次与槽位**：`20261231-g34x` / `P07`
- **分类**：`C`（真实需求实用工具）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/auditor.py`

## 项目概述
面向网页变更监控平台 changedetection.io 的离线配置审计器，覆盖 CVE-2026-71204 (GHSA-84vg-9r54-xpgh) 与 CVE-2026-27645 (GHSA-mw8m-398g-h89w) 版本基线、linuxserver 镜像识别、空白密码/弱令牌与无鉴权公网暴露检测。

## 核心机制与 V2 整改亮点
V2 修复文件句柄泄漏（with 上下文管理）、新增 linuxserver/changedetection 镜像变体与纯空白 SALTED_PASS 检测、补全 Compose 内联环境与 .env 制表符注释解析。

> **实测结论**：双 CVE（71204 + 27645）独立规则审计，兼容官方与 linuxserver 镜像，零 ResourceWarning。

## 真实需求与漏洞证据
- https://github.com/advisories/GHSA-84vg-9r54-xpgh
- https://github.com/advisories/GHSA-mw8m-398g-h89w

## 参考项目与差距分析
- https://github.com/advisories/GHSA-84vg-9r54-xpgh
- https://github.com/advisories/GHSA-mw8m-398g-h89w
- https://nvd.nist.gov/vuln/detail/CVE-2026-71204
- https://nvd.nist.gov/vuln/detail/CVE-2026-27645
- https://github.com/dgtlmoon/changedetection.io

**差距分析**：changedetection.io 社区广泛使用官方镜像与 linuxserver.io 镜像双线部署，现有文档缺少面向双 CVE 与 RSS/API 令牌暴露的自动化离线配置核查工具。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
