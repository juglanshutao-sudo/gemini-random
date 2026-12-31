# P10 · Mastodon .env.production 联邦社交实例安全配置离线审计器

- **项目 ID**：`mastodon-env-fediverse-sec-auditor--gem69r3--p10`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：C · 自托管安全配置审计与协议防御工具
- **入口文件**：`mastodon_auditor.py`
- **独立评审人数**：1
- **真实需求证据**：是（面向生产自托管配置/协议安全审计高频痛点）

## 简介

面向 Mastodon 联邦社交实例 .env.production 的零依赖离线安全审计 CLI，覆盖 MST-01..MST-10（SECRET_KEY_BASE/OTP_SECRET 熵与复用检查、Active Record 加密密钥、LOCAL_HTTPS、SMTP 证书与 STARTTLS、Redis 认证、PostgreSQL 密码、S3 协议、AUTHORIZED_FETCH 与 IPv4/IPv6 CIDR 级 SSRF 防护）。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 检出严重 SSRF 绕过缺陷：MST-10 仅用子串匹配 0.0.0.0/0、127.0.0.1、169.254.169.254，无法检出 ::1/128、::/0、169.254.0.0/16、10.0.0.0/8 等 CIDR/IPv6 范围；另指出 MST-01 接受全零及重复密钥、MST-06 漏检仅配 REDIS_URL 且无密码场景、MST-08 漏检 S3_ENABLED=1。
- **V3**：基于 ipaddress.ip_network 重构 MST-10 实现 IPv4/IPv6 CIDR 重叠检测；MST-01 拒绝全零十六进制及 SECRET_KEY_BASE==OTP_SECRET 复用；MST-06 统一解析 REDIS_URL 密码；MST-08 兼容 1/true；升级引号感知 parse_dotenv；自测 12/12 检出且安全配置 100 分通过。

## 参考资料

- [Mastodon Official Documentation — Configuration Environment Variables](https://docs.joinmastodon.org/admin/config/)
- [Mastodon Security — SSRF Protection & ALLOWED_PRIVATE_ADDRESSES](https://docs.joinmastodon.org/admin/config/#allowed_private_addresses)
- [Rails Guides — Active Record Encryption](https://guides.rubyonrails.org/active_record_encryption.html)
