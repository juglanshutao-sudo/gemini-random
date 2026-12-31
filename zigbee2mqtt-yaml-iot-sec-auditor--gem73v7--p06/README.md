# Zigbee2MQTT (configuration.yaml) 离线安全配置审计器

- **项目 ID**：`zigbee2mqtt-yaml-iot-sec-auditor--gem73v7--p06`
- **批次 / 槽位**：`20261231-gem-73v7` / `P06`
- **分类**：C · 自托管配置与协议离线安全审计工具
- **入口文件**：`audit_zigbee2mqtt.py`
- **独立评审人数**：1 名

## 项目简介与实测结果

针对 Zigbee2MQTT configuration.yaml 的离线安全审计工具，覆盖 permit_join 常开（含字符串 'true'）、非回环明文 mqtt:///ws://（严格 urlparse 主机名判定）、禁用 TLS 校验证书、默认公开 network_key/pan_id（含十六进制字符串）与未鉴权前端等 10 条规则。

## 真实需求证据

Zigbee2MQTT 官方安全指南明确警示，默认公开 network_key、长期开启 permit_join: true、未鉴权前端以及明文远程 MQTT 连接是智能家居 Zigbee 网格最常见的实际攻防风险。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出子串匹配 localhost 可被 mqtt://localhost.evil.com 绕过、未覆盖 ws:// 明文 WebSocket、未处理字符串 'true' 形式的 permit_join、数值型密码及十六进制字符串 pan_id。
- **V3**：改用 urllib.parse.urlparse 严格提取 scheme 与 hostname 拦截非回环 mqtt/ws，补齐字符串布尔值、数值密码及 int(s, 0) 十六进制 pan_id 校验，自测与 V3 边界用例全部通过（insecure=9, secure=0, v3_edge=PASS）。

## 权威参照（≥ 3 项）

- [Zigbee2MQTT Docs — Securing Your Setup](https://www.zigbee2mqtt.io/guide/configuration/)
- [Zigbee2MQTT Docs — MQTT & Frontend Configuration](https://www.zigbee2mqtt.io/guide/configuration/mqtt.html)
- [OASIS MQTT Version 5.0 Security Considerations](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
