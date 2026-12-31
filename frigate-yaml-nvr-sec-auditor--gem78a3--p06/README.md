# Frigate 自托管 AI NVR config.yml 安全配置审计器

- **项目编号**：`frigate-yaml-nvr-sec-auditor--gem78a3--p06`
- **所属批次**：`20270101-gem-78a3`（P06）
- **类别**：C · 自托管与DevSecOps配置安全审计
- **当前阶段**：V3（已完成）
- **独立评审人数**：1

## 项目简介

离线审计 Frigate NVR `config.yml` 的 Python 安全配置审计器（FR-01~FR-07），检测未开启认证、cookie_secure 缺失、cameras 与 go2rtc 全量流 URL（rtsp/rtsps/http/https/onvif）明文凭据、MQTT 明文密码与 tls_insecure 风险及录像留存期过长问题。

## 真实需求证据

Frigate AI NVR 广泛用于家庭与中小企业自托管安防监控，真实配置中极易遗漏开启内置 auth.enabled、在 cameras/go2rtc 流 URL 中明文写入 RTSP/ONVIF 密码、关闭 MQTT TLS 校验或设置过长录像保留期导致磁盘耗尽。

## V3 评审修复与复验记录

响应独立评审意见：(1) 增加 `yaml.YAMLError` 安全捕获；(2) 使用 `urllib.parse` + 严格 `^{FRIGATE_[A-Z0-9_]+}$` 占位符校验覆盖 rtsp/rtsps/http/https/onvif 并全量收集受影响摄像头与 go2rtc 流（移除提前 break）；(3) 补齐 `mqtt.tls_insecure: true` 与 `auth.cookie_secure is not True` 规则。复验 PASS（insecure=7, score=0; hardened=0, score=100）。

## 权威参照

- [Frigate NVR Official Configuration & Authentication Docs](https://docs.frigate.video/configuration/authentication/)
- [Frigate NVR GitHub Repository](https://github.com/blakeblackshear/frigate)
- [OWASP IoT Security Verification Standard (ISVS)](https://owasp.org/www-project-iot-security-verification-standard/)
