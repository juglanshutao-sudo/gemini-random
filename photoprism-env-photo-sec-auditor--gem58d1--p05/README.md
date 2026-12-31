# PhotoPrism 自托管相册服务 .env 安全审计器

- **项目 ID**：`photoprism-env-photo-sec-auditor--gem58d1--p05`
- **所属批次**：`20261231-gem-58d1`（槽位 `P05`）
- **分类**：C · 自托管配置与前端安全离线审计工具
- **入口文件**：`audit_photoprism.py`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

零依赖 Python CLI，离线审计 PhotoPrism 自托管 `.env` 配置（8 条规则 `PP-001`~`PP-008`），检测默认/弱管理员密码、public 免登录模式、非回环明文 HTTP、禁用 TLS、弱/缺失数据库密码、生产环境调试开关及 0.0.0.0 无 HTTPS 绑定，并具备畸形 IPv6 URL 容错保护。

## 真实需求证据

PhotoPrism 官方安全与反向代理文档及社区部署讨论反复警示：自托管用户沿用 docker-compose 示例中的默认管理员密码 `insecure`、误设 `PHOTOPRISM_AUTH_MODE=public` 或在公网明文 HTTP 暴露个人相册，极易造成隐私照片泄露。

## 实测与验收结果

- `python3 audit_photoprism.py --self-test` 输出 `insecure_findings=8, secure_findings=0, loopback_findings=0`；畸形 IPv6 URL 回归零崩溃 PASS。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 审核 WARN：`--self-test` 全通过（8/0/0），但发现 `audit_config()` 中 `urlparse()` 未捕获 `ValueError`，传入畸形 IPv6 URL（如 `http://[invalid`）会崩溃。
- **V3**：采纳评审员 B 意见：新增 `safe_urlparse()` 统一捕获 `ValueError` 并加固 `is_loopback_url()` 与 `audit_config()`；复跑 `--self-test`（8/0/0）与畸形 IPv6 回归测试均 PASS。

## 权威参照（≥ 3 项）

- [PhotoPrism Docs — Security & Authentication Options](https://docs.photoprism.app/getting-started/config-options/#security)
- [PhotoPrism Docs — HTTPS & Reverse Proxy Setup](https://docs.photoprism.app/getting-started/proxies/)
- [OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
