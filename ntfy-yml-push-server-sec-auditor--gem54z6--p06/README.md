# ntfy 自托管推送服务 server.yml 安全审计器

- **项目编号**：`ntfy-yml-push-server-sec-auditor--gem54z6--p06`
- **所属批次**：`20261231-gem-54z6`（槽位 `P06`）
- **分类**：C · 真实需求驱动的工程安全审计与协议调试
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`audit_ntfy.py`

## 项目简介

针对自托管 ntfy server.yml 的离线安全审计 CLI，覆盖默认开放读写权限（auth-default-access）、公开注册、代理信任头通配（*/0.0.0.0/0/::/0）、上游公共服务器隐私泄漏、附件配额缺失与非 HTTPS 公网地址（self-test 7/0）。

## 验证与复测结果

- python3 audit_ntfy.py --self-test -> NTFY SELF-TEST PASS: insecure=7, hardened=0。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 B 意见：扩展 proxy-trusted-hosts 检测至 0.0.0.0/0 与 ::/0、收紧 upstream-base-url 为精确主机/子域匹配（消除子串误报）、将 attachment-total-size-limit 为 0/0B/0M 视为未设限，并增加 YAML 加载异常处理，复验 --self-test 通过（7/0）。

## 权威参照

- [ntfy Official Docs — Self-Hosting & Configuration](https://docs.ntfy.sh/config/)
- [ntfy GitHub Repository — Access Control & Security](https://github.com/binwiederhier/ntfy)
- [OWASP Authentication & Access Control Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
