# OwnTracks Recorder (`.conf` / `.env`) 位置隐私与安全审计器

- **项目编号**：`owntracks-recorder-conf-sec-auditor--gem86i1--p07`（批次 `20270101-gem-86i1` / 槽位 `P07`）
- **分类**：C · 真实运维需求与离线安全审计工具
- **状态**：已完成（V3）｜独立评审数：1
- **入口文件**：`owntracks_conf_auditor.py`

## 简介
面向自托管 GPS 轨迹记录器 OwnTracks Recorder 的离线隐私安全审计器，防范无认证 HTTP 历史轨迹公网暴露、MQTT 明文传输/缺 CAFILE、全量 # 通配符订阅、弱口令、临时目录及 Lua Hook 路径注入。

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 1 名独立只读评审。
- **V3**：根据独立评审修复：统一 is_loopback（支持 [::1]）、将 OTR-002 覆盖至任意非回环端口缺 CAFILE 场景、增加密码最小长度 12 位检查、规范化 /tmp /var/tmp /dev/shm 检测，并保留 MQTT 通配符值 # 不被误当行内注释。

## 权威参照（≥ 3 项）
- [OwnTracks Recorder Official Repository & Configuration](https://github.com/owntracks/recorder)
- [OwnTracks Booklet — Security & TLS for MQTT](https://owntracks.org/booklet/features/tlscert/)
- [OASIS MQTT v5.0 Security Considerations](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
