# P07 · AdGuard Home YAML DNS 服务配置安全审计器

- **项目 ID**：`adguard-home-yaml-dns-sec-auditor--gem70s4--p07`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：C · 真实需求安全配置审计、协议调试与工程工具
- **入口文件**：`audit_adguard.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是

## 项目概述

面向真实自托管网络级 DNS 过滤服务 AdGuard Home 的 AdGuardHome.yaml 静态安全审计器，覆盖 8 条安全基线（明文通配管理界面、空管理员列表、未强制 HTTPS/明文 DoH、开放解析器 DDoS 放大风险、明文上游 DNS、DNSSEC 与查询日志审计）。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 http.address 为 null 时未归一到通配默认地址、AGH-006 对带 [/domain/] 前缀的加密上游误报明文，以及 main() 缺少 YAML/IO 异常处理。
- **V3**：规范化 null/空 http.address 并补充 :: 与 :port 识别、剥离 [/.../] 域名路由前缀后再判加密协议并捕获 YAMLError/OSError；--self-test（6 漏洞 / 0 误报）及边界回归全通过。

## 权威参考参照

- [AdGuard Home Wiki — Configuration File (AdGuardHome.yaml)](https://github.com/AdguardTeam/AdGuardHome/wiki/Configuration)
- [AdGuard Home GitHub Repository (AdguardTeam/AdGuardHome)](https://github.com/AdguardTeam/AdGuardHome)
- [AdGuard Home Wiki — Encryption (DoH/DoT/DoQ)](https://github.com/AdguardTeam/AdGuardHome/wiki/Encryption)
