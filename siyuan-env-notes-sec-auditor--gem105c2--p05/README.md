# SiYuan 思源笔记自托管服务端（.env）配置安全审计器

- **项目编号**: `siyuan-env-notes-sec-auditor--gem105c2--p05`
- **批次**: `20270102-gem-105c2`（槽位 `P05`）
- **分类**: C · 安全配置审计与协议调试
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

Python CLI + 离线 HTML 双端一致的 SiYuan .env 安全审计器，覆盖 SY-001 至 SY-007 规则（鉴权码强度、BYPASS、PUID=0、监听地址、公网 HTTP/非法 URL）；V3 修复双引号转义截断并实现 HTML 与 Python 全量规则对齐。

## 真实需求证据

自托管双链笔记 SiYuan（思源笔记）在 Docker 公网部署中频繁出现未配置或弱 SIYUAN_ACCESS_AUTH_CODE、误开 BYPASS、以 PUID=0 运行、直接绑定 0.0.0.0 与明文 HTTP 同步等高危暴露（对应思源官方 Docker 安全部署文档与社区安全通告）。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 B（NEEDS_FIX）：指出 parse_dotenv 在双引号转义 \" 处截断；HTML 缺少 SIYUAN_LISTEN 回退、SY-007 非法 URL 检测、完整 WEAK_CODES 及精确 hostname 匹配（防 localhost.evil.com 绕过）。
4. **V3**: 双端 parse_dotenv 支持 \" 与 \\ 转义；HTML 同步补齐 SIYUAN_LISTEN、new URL() 精确主机校验、SY-007 与完整弱口令集；Python 3/3 单测与 Node VM 双端一致性验证全部通过。

## 权威参照（≥ 3 项）

- [SiYuan Official Docs — Docker Self-Hosting & Access Auth Code](https://github.com/siyuan-note/siyuan)
- [OWASP Docker Security Cheat Sheet — Non-root User & Bind Scope](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
- [Mozilla SSL Configuration Generator — Reverse Proxy TLS Best Practices](https://ssl-config.mozilla.org/)
