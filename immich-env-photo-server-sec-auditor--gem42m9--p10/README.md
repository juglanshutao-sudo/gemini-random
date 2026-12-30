# Immich 自托管相册服务器 .env 安全审计器

- **项目编号**：`immich-env-photo-server-sec-auditor--gem42m9--p10`（批次 `20261231-gem-42m9` / 槽位 `P10`）
- **分类**：`C` — 真实运维安全与Web协议审计工具
- **入口文件**：`audit_immich.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是

## 项目简介

审计自托管 Immich 照片库 .env 配置，检查默认 DB_PASSWORD、弱 JWT_SECRET、未鉴权/弱口令 Redis、DEBUG EXIF 日志泄漏与全量遥测。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：根据 Reviewer #2 意见将弱/默认 REDIS_PASSWORD 升级为 CRITICAL 严重级别。

## 权威参考资料

- [Immich Docs — Environment Variables](https://immich.app/docs/install/environment-variables/)
- [Immich Docs — Securing & Reverse Proxy Setup](https://immich.app/docs/administration/reverse-proxy/)
- [CIS Docker Benchmark](https://www.cisecurity.org/benchmark/docker)
