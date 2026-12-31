# WriteFreely config.ini 联邦博客平台零依赖安全审计器

- **项目编号**：`writefreely-ini-blog-sec-auditor--gem65m8--p06`
- **所属批次**：`20261231-gem-65m8`（槽位 `P06`）
- **类别**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_writefreely.py`
- **独立评审数**：1

## 项目简介

针对 ActivityPub 联邦轻量博客引擎 WriteFreely 的 config.ini 静态安全审计 CLI 工具，覆盖明文绑定、TLS 证书缺失、弱数据库口令、开放注册、ActivityPub 联邦暴露与非 HTTPS 站点主机等 9 项规则，支持带端口及 IPv6 方括号回环地址规范化解析。

## 真实需求证据

WriteFreely 自托管管理员在启用 ActivityPub 联邦功能时经常遗漏 TLS 配置、开放公网注册或暴露明文数据库绑定，部署前需要零依赖 INI 静态审计工具拦截高危误配。

## 实测验证结果

--self-test PASS（bad_findings=9, good_findings=0）；[::1] 与 127.0.0.1:5432 边界用例 0 误报。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX (MEDIUM)：指出回环地址检查未剥离 [::1] 方括号与 127.0.0.1:5432 端口后缀导致误报，且 INI 值去引号未区分成对引号。
- **V3**：已新增 _normalize_host 精确剥离 IPv6 方括号与 :port 后缀并升级 parse_ini_text 成对引号解析；复验 [::1] 与 127.0.0.1:5432 边界用例 findings=[] 零误报，--self-test PASS（bad_findings=9, good_findings=0）。

## 参考资料

- [WriteFreely Official Documentation — Configuration (config.ini)](https://writefreely.org/docs/latest/admin/config)
- [WriteFreely GitHub Repository](https://github.com/writefreely/writefreely)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
