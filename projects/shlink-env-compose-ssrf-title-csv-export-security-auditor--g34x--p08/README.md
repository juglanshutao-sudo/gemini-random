# Shlink 离线配置与 Compose SSRF/CSV 导出安全审计器 (CVE-2026-50887 / 18738)

- **批次与槽位**：`20261231-g34x` / `P08`
- **分类**：`C`（真实需求实用工具）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/auditor.py`

## 项目概述
面向自托管短链服务 Shlink 的离线配置与 Compose 安全审计器，将 CVE-2026-50887 (GHSA-p85r-x2wj-mxqj, 标题抓取 SSRF) 与 CVE-2026-18738 (GHSA-ghrv-q878-w45x, CSV 导出注入) 拆分为独立审计规则，并核查 HTTPS、API 密钥与代理信任边界。

## 核心机制与 V2 整改亮点
V2 拆分独立 CVE-2026-18738 规则 ID、支持 Compose 内联环境变量与 @sha256/仓库端口镜像标签、标准化 SARIF 2.1.0 POSIX 相对路径与默认严重级配置。

> **实测结论**：SSRF 开关与双 CVE 独立映射，输出标准 SARIF 2.1.0 与严格 CI 退出码。

## 真实需求与漏洞证据
- https://github.com/advisories/GHSA-p85r-x2wj-mxqj
- https://github.com/advisories/GHSA-ghrv-q878-w45x

## 参考项目与差距分析
- https://github.com/advisories/GHSA-p85r-x2wj-mxqj
- https://github.com/advisories/GHSA-ghrv-q878-w45x
- https://nvd.nist.gov/vuln/detail/CVE-2026-50887
- https://nvd.nist.gov/vuln/detail/CVE-2026-18738
- https://github.com/shlinkio/shlink

**差距分析**：Shlink 部署依赖大量环境变量控制短链标题自动抓取与重定向安全，传统依赖扫描无法联立检测 AUTO_RESOLVE_TITLES 等 SSRF 放大开关与 CSV 导出脆弱版本。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
