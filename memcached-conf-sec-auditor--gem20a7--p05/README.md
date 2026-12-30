# Memcached 配置文件离线安全基线审计工具

- **项目编号**：`memcached-conf-sec-auditor--gem20a7--p05`（Batch `20261230-gem-20a7` / `P05`）
- **类别**：`C` — 安全审计与配置治理
- **入口文件**：`memcached_sec_audit.py`
- **当前状态**：`已完成`（`V3`）

## 简介

离线审计 /etc/memcached.conf 与 CLI 启动参数的安全基线工具，覆盖 UDP 反射放大防护（-U 0）、非回环监听暴露、root 运行、SASL/TLS 认证及内存/连接上限检查，支持连写短参数与 Unix Socket 模式。

## 真实需求证据

Memcached 暴露公网与默认开启 UDP 端口曾引发历史性 1.35 Tbps DDoS 反射放大攻击（CVE-2018-1000115），在 CI/CD 与生产运维中离线审计 memcached.conf 的 UDP/绑定地址/权限/SASL-TLS 基线具有明确高频刚需。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #2 发现 3 个 MAJOR 缺陷：连写短参数（-U0/-l127.0.0.1）被静默忽略、MEM-005/006 未校验超界或负值（-m 999999 / -c -5）、Unix Socket 模式（-s）误报 MEM-002；以及后覆盖前与 CI 退出码 MINOR 问题。
- **V3**：全面加固 parse_memcached_conf 支持连写短参数，修复 MEM-005/006 范围与负值检查、支持 -s Unix Socket 免误报、改为后声明覆盖语义并在 CRITICAL/HIGH 时返回退出码 1，扩展 --self-test 全量 PASS。

## 参考资料

- [Memcached Wiki — Securing Memcached](https://github.com/memcached/memcached/wiki/ConfiguringServer)
- [NVD — CVE-2018-1000115 (Memcached UDP Amplification)](https://nvd.nist.gov/vuln/detail/CVE-2018-1000115)
- [Cloudflare — Memcrashed: Major amplification attacks from UDP port 11211](https://blog.cloudflare.com/memcrashed-major-amplification-attacks-from-port-11211/)
