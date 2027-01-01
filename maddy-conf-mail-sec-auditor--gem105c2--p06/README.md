# Maddy 自托管邮件服务器（maddy.conf）安全审计器

- **项目编号**: `maddy-conf-mail-sec-auditor--gem105c2--p06`
- **批次**: `20270102-gem-105c2`（槽位 `P06`）
- **分类**: C · 安全配置审计与协议调试
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

支持块级作用域解析的 Maddy maddy.conf 离线安全审计器（MD-001 至 MD-007），精确区分全局与块级 TLS/auth 配置并防止跨块遮蔽与 hostname 子串误漏报；Python 与 HTML 双端完全一致。

## 真实需求证据

自托管一体化邮件服务器 Maddy（SMTP/IMAP/Submission）在生产配置中常因 tls off、insecure_auth yes、未认证 submission 开放中继（Open Relay）或遗漏 SPF/DKIM/DMARC 导致凭证泄露与邮件拒收（对应 Maddy 官方配置文档与邮件安全基线）。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 B（NEEDS_FIX）：指出跨块全局正则会导致 submission 的 tls 遮蔽 imap 143 的 MD-003、imap 的 auth 遮蔽 submission 的 MD-007；hostname 包含 dkim/spf 字样会误逃逸 MD-005/MD-006；strip_comments 未处理 \" 且 HTML 未去注释。
4. **V3**: 在 Python 与 HTML 双端实现转义感知 strip_comments 与花括号块解析器 extract_top_level_and_blocks，按块校验 IMAP TLS 与 Submission auth，并将 DKIM/SPF/DMARC 限定为邮件块内指令词边界匹配；Python 4/4 单测与 Node VM 双端验证通过。

## 权威参照（≥ 3 项）

- [Maddy Mail Server Official Documentation — Configuration Reference](https://maddy.email/reference/config-syntax/)
- [RFC 7208 / RFC 6376 / RFC 7489 — SPF, DKIM & DMARC Email Authentication](https://datatracker.ietf.org/doc/html/rfc7489)
- [RFC 8314 — Cleartext Considered Obsolete (Use of TLS for Email Submission and Access)](https://datatracker.ietf.org/doc/html/rfc8314)
