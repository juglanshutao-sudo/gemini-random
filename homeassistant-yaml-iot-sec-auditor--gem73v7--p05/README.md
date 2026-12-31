# Home Assistant (configuration.yaml) IoT 离线安全审计器

- **项目 ID**：`homeassistant-yaml-iot-sec-auditor--gem73v7--p05`
- **批次 / 槽位**：`20261231-gem-73v7` / `P05`
- **分类**：C · 自托管配置与协议离线安全审计工具
- **入口文件**：`audit_homeassistant.py`
- **独立评审人数**：1 名

## 项目简介与实测结果

支持 !secret / !include / !env_var（含标量、序列与映射节点）的 Home Assistant configuration.yaml 离线安全审计器，覆盖 X-Forwarded-For 宽泛 CIDR（prefixlen <= 1）欺骗、免密登录、CORS 通配符、明文 external_url 与字符串/数值硬编码凭据等 9 条规则。

## 真实需求证据

Home Assistant 自托管智能家居社区中，大量暴露在公网的实例因配置 trusted_proxies: 0.0.0.0/0、trusted_networks 免密登录、关闭 ip_ban_enabled 或在 configuration.yaml 中硬编码 MQTT/数据库明文凭据而遭遇未授权接管。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 !env_var [VAR, default] 序列节点导致 construct_scalar 崩溃、数值型硬编码密码被漏检、以及 0.0.0.0/1 等超宽 CIDR 绕过字符串集合匹配。
- **V3**：新增多节点类型安全构造器 _construct_any、支持非布尔数值凭据告警、引入 ipaddress.ip_network 拦截 prefixlen <= 1 超宽网段，自测与 V3 边界用例全部通过（insecure=8, secure=0, v3_edge=PASS）。

## 权威参照（≥ 3 项）

- [Home Assistant Docs — Securing Your Instance](https://www.home-assistant.io/docs/configuration/securing/)
- [Home Assistant Docs — HTTP Integration (trusted_proxies & ip_ban)](https://www.home-assistant.io/integrations/http/)
- [OWASP IoT Top 10](https://owasp.org/www-project-internet-of-things/)
