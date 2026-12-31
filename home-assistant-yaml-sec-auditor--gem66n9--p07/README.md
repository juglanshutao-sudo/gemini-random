# Home Assistant configuration.yaml 零依赖智能家居安全审计器

- **项目编号**：`P07` (`home-assistant-yaml-sec-auditor--gem66n9--p07`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_home_assistant.py`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

支持 Home Assistant 自定义 !secret / !include / !env_var YAML 标签的安全静态审计器，使用 ipaddress 校验通配符 CIDR 代理与可信网段、按需检测 http.ip_ban_enabled、识别硬编码凭据（排除元数据后缀误报）与 urlparse 解析 recorder.db_url 内嵌密码。

## 真实需求证据

自托管智能家居平台 Home Assistant 在反代与外网访问配置中常出现 trusted_proxies 设为 0.0.0.0/0 导致 IP 伪造、关闭 ip_ban_enabled、trusted_networks 绕过登录，以及在 configuration.yaml 中明文硬编码密码与 recorder db_url 凭据（未用 !secret），需支持自定义 YAML 标签的静态审计器。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出缺少 http: 块时 HA-002 误报、HA-006 误报元数据键名、HA-007 简易切分可能误判无密码端口 URL、HA-001/005 应使用 ipaddress 校验等效 /0 网段。
- **V3**：已按评审员 B 意见逐项重构：HA-002 仅在存在 http 块时触发；HA-006 排除 _header/_name/_url/_file/_path/_type/_env 后缀；HA-007 改用 urlparse().password 并豁免 !include；HA-001/005 引入 ipaddress.ip_network prefixlen==0 校验，复跑 --self-test 通过（vuln=6, hardened=0）。

## 权威参照（≥3）

- [Home Assistant Documentation — HTTP Integration & Reverse Proxy Security](https://www.home-assistant.io/integrations/http/)
- [Home Assistant Documentation — Storing Secrets (!secret)](https://www.home-assistant.io/docs/configuration/secrets/)
- [Home Assistant Documentation — Authentication Providers (trusted_networks)](https://www.home-assistant.io/docs/authentication/providers/)
