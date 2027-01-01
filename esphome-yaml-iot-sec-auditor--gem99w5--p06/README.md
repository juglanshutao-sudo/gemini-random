# ESPHome (YAML) 物联网固件配置离线安全审计器

- **项目 ID**：`esphome-yaml-iot-sec-auditor--gem99w5--p06`
- **批次 / 槽位**：`20270102-gem-99w5` / `P06`
- **类别**：C（工程安全审计与离线调试）
- **入口文件**：`esphome_audit.py`
- **配额属性**：探索研发=否 · 真实需求证据=是 · 独立评审=1 人次
- **当前状态**：`已完成 (V3)`

## 简介

零依赖 Python CLI 离线审计 ESPHome 设备 YAML，检测明文 Wi-Fi/OTA/API 密码、禁用 API 加密、未加锁 Web Server、开放热点与不安全日志等级等 9 项 IoT 固件安全缺陷。

## V3 评审修复与验证记录

应用 Reviewer-B 评审修复：加入 `expandtabs(2)` 制表符缩进归一化、新增 `networks.password` 嵌套检测与转义引号注释剥离；自测输出 `ESPHOME_SELF_TEST_PASS: insecure_findings=9, secure_findings=0`。

## 真实权威参照

- [ESPHome Official Docs: Native API Component (Encryption)](https://esphome.io/components/api.html)
- [ESPHome Official Docs: OTA Update & Security](https://esphome.io/components/ota/)
- [OWASP Internet of Things (IoT) Top 10](https://owasp.org/www-project-internet-of-things/)
