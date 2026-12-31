# P10 · Casdoor conf/app.conf 开源身份认证平台安全审计器

- **项目 ID**：`casdoor-conf-iam-sec-auditor--gem70s4--p10`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：C · 真实需求安全配置审计、协议调试与工程工具
- **入口文件**：`audit_casdoor.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是

## 项目概述

面向真实开源 IAM/SSO 平台 Casdoor 的 Beego conf/app.conf 静态安全审计器，覆盖 8 条生产风险规则（runmode=dev、isDemoMode、弱/明文数据库 DSN、未配置/HTTP origin、过长验证码有效期、远程无认证 Redis、明文 LDAP 389）。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 parse_beego_conf 对引号后行尾注释解析不严谨、MySQL DSN 正则无法处理含 @ 密码及 IPv6 主机、LOCAL_HOSTS 含空串、redisEndpoint 切分未兼容 [::1]:6379 及缺少 IO 异常捕获。
- **V3**：重构引号状态机解析器、升级贪婪 MySQL DSN 正则与 IPv6 方括号解析、清理 LOCAL_HOSTS 空串并捕获 OSError；--self-test（8 漏洞 / 0 误报）及边界回归全通过。

## 权威参考参照

- [Casdoor Official Documentation — Server Configuration (app.conf)](https://casdoor.org/docs/basic/server-installation)
- [Casdoor GitHub Repository (casdoor/casdoor)](https://github.com/casdoor/casdoor)
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
