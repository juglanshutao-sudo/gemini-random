# Homepage (settings.yaml / .env) 自托管仪表盘离线安全审计器

- **项目编号**：`homepage-yaml-dashboard-sec-auditor--gem96t2--p05`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P05`)
- **类别**：`C` — 真实安全配置审计与协议离线调试器
- **入口文件**：`audit_homepage.py`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`1` 名

## 项目概述

面向高星开源自托管仪表盘 gethomepage/homepage 的零依赖离线安全配置审计器：覆盖 8 条核心规则（HP-001~HP-008），检测 HOMEPAGE_ALLOWED_HOSTS 通配符、YAML 明文密钥、弱环境变量、非回环 HTTP/WS、直挂 docker.sock、全网卡绑定（0.0.0.0/::）及 NEXT_PUBLIC_* 前端密钥泄露，加固基线 0 误报。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应独立评审 Reviewer-B（PASS_WITH_SUGGESTIONS）：修复 strip_inline_comment 双引号内转义字符处理，扩展 HP-003 敏感键名、HP-005 明文 ws:// 与 HP-007 IPv6 全网卡 :: 检测，自测 8/8 规则全命中、0 误报。

## 真实权威参照

- [Homepage Official Docs: Environment Secrets & Allowed Hosts](https://gethomepage.dev/installation/)
- [Homepage Official Docs: Docker Socket Proxy Security](https://gethomepage.dev/configs/docker/)
- [OWASP Cheat Sheet Series: Docker Security & Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
