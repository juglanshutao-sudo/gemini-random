# Eclipse Mosquitto MQTT 配置文件离线安全基线审计工具

- **项目 ID**：`mosquitto-mqtt-conf-sec-auditor--gem21b8--p05`
- **所属批次**：`20261230-gem-21b8`（槽位 `P05`）
- **分类**：C — 安全审计与配置治理
- **定位与评审**：含真实需求证据（1 名独立评审）
- **入口文件**：`mosquitto_sec_audit.py`

## 项目简介

离线审计 mosquitto.conf 的 MQTT Broker 安全基线 CLI，支持按 listener 作用域精细检查匿名访问（allow_anonymous）、非回环明文监听暴露、TLS 证书与最低版本、password_file/acl_file 鉴权及连接上限。

## 真实需求证据

工业与物联网部署中大量暴露公网的 Mosquitto MQTT Broker 因默认/误配 allow_anonymous true 或缺少监听级 TLS 导致设备遥测泄露与未授权控制，离线配置安全审计在 CI/CD 与边缘发布流水线中属于高频运维刚需。

## 运行与验证

运行 `python3 mosquitto_sec_audit.py --self-test` 或 `python3 mosquitto_sec_audit.py /etc/mosquitto/mosquitto.conf`。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2 发现 2 个 MAJOR 缺陷：扁平全局键值表掩盖多 listener 局部缺口（某 listener 配置 TLS 会屏蔽另一明文 listener），且未标记非 1883 端口的非回环明文暴露；另指出引号内 # 注释截断与 IPv6 [::1] 识别边界。
- **V3**：重构为按 listener 作用域独立审计，对所有非回环监听（含非 1883 端口）严格校验 TLS 凭证、补齐 [::1] 回环识别与引号安全注释剥离，扩展 --self-test 全量 PASS（bad=6, good=0, multi_listener=PASS）。

## 权威参照

- [Eclipse Mosquitto — mosquitto.conf(5) Official Documentation](https://mosquitto.org/man/mosquitto-conf-5.html)
- [Eclipse Mosquitto — Authentication & TLS Security Guide](https://mosquitto.org/documentation/authentication-methods/)
- [OWASP — IoT Top 10 (Insecure Network Services & Ecosystem)](https://owasp.org/www-project-internet-of-things/)
