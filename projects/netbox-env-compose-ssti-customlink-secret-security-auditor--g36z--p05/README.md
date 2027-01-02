# NetBox 自托管部署离线安全审计器 (CVE-2026-104073 Custom Links SSTI / Secret / Debug)

- **批次与槽位**：`20261231-g36z` / `P05`
- **类别**：`C`（探索研发：`False`，真实需求：`True`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/cli.py`

## 项目简介

针对 NetBox DCIM/IPAM 自托管部署（CVE-2026-104073 Custom Links Jinja2 SSTI，影响 2.9.5 至 <4.7.0），离线静态审计 docker-compose.yml、.env 与 configuration.py，输出文本/JSON/SARIF 2.1.0 报告与 --fail-on CI 退出码。

## 核心机制与 V2 整改亮点

V2 增强带 @sha256 摘要固定镜像标签与预发布版本（如 4.7.0-beta.1）的精确受影响判定、行内注释与 ${VAR:-default} 默认值解析、多服务环境变量隔离及长语法 127.0.0.1 端口防误报。

## 快速运行与复验

```bash
python3 src/cli.py --help
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://www.cve.org/CVERecord?id=CVE-2026-104073
- https://github.com/netbox-community/netbox
- https://netboxlabs.com/blog/netbox-community-hits-20000-github-stars/

**差距分析**：NetBox 官方仓库与 20k+ Star 社区生态缺乏面向 Docker Compose / .env / configuration.py 的纯离线零依赖 CVE-2026-104073 与密钥/调试开关合规门禁工具。

## 真实需求证据

- https://www.cve.org/CVERecord?id=CVE-2026-104073
- https://netboxlabs.com/blog/netbox-community-hits-20000-github-stars/

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R4 Security Red-Team)
- **视觉检查**：`not_applicable_cli_auditor`
- **整改结论**：R4 指出 @sha256 摘要标签绕过 CVE 检查、预发布号误判为已修复、行内注释污染与长语法环回端口误报。V2 全部修复并补充红队回归测试通过。
