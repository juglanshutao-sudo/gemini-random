# ProFTPD proftpd.conf 离线安全基线审计工具

- **项目 ID**：`proftpd-conf-sec-auditor--gem22c9--p06`
- **所属批次**：`20261230-gem-22c9`（槽位 `P06`）
- **分类**：C — 安全审计与配置治理
- **定位与评审**：含真实需求证据（1 名独立评审）
- **入口文件**：`proftpd_sec_audit.py`

## 项目简介

离线审计 ProFTPD proftpd.conf 的 FTP/FTPS 安全基线 CLI，检查 <Anonymous> 匿名块、RootLogin、DefaultRoot chroot 隔离、TLSEngine/TLSRequired 强制加密、多行 TLSProtocol 过时协议（含 ALL 未完整排除）与 ServerIdent 指纹隐藏。

## 真实需求证据

传统文件传输网关中 ProFTPD 若未强制开启 FTPS、遗漏 DefaultRoot 沙箱或允许匿名/Root 登录将导致明文凭据窃取与主机文件泄露，离线配置基线扫描可直接在 CI 拦截高危变更。

## 运行与验证

运行 `python3 proftpd_sec_audit.py --self-test` 或 `python3 proftpd_sec_audit.py /etc/proftpd/proftpd.conf`。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2 发现 2 个 MAJOR 缺陷：TLSProtocol ALL -SSLv2 -SSLv3 未检出仍开放的 TLSv1.0/TLSv1.1；且仅检查首个 TLSProtocol 指令忽略后续覆盖行。
- **V3**：改为遍历全部 TLSProtocol 声明并严格校验 ALL 模式下 -SSLv2/-SSLv3/-TLSv1/-TLSv1.1 完整排除，--self-test 全量 PASS（bad=6, good=0, all_proto_negation=PASS）。

## 权威参照

- [ProFTPD Official Docs — mod_tls Configuration & Security](http://www.proftpd.org/docs/contrib/mod_tls.html)
- [ProFTPD Official Docs — Chrooting Users with DefaultRoot](http://www.proftpd.org/docs/howto/Chroot.html)
- [OWASP — Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
