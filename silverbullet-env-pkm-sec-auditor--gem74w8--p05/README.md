# P05 · SilverBullet 自托管 PKM (.env) 离线安全审计器

- **项目 ID**：`silverbullet-env-pkm-sec-auditor--gem74w8--p05`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：C · 自托管配置与协议离线安全审计工具
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`audit_silverbullet.py`
## 项目简介

针对自托管知识库 SilverBullet 的离线 .env 安全审计 CLI，覆盖公网绑定无认证、弱 SB_USER 密码、短 SB_AUTH_TOKEN、公网开启 SB_SHELL_BACKEND=local 宿主机命令执行、关闭登录锁定、Unsafe HTML 存储型 XSS 及调试日志等 7 条规则。

## 真实需求证据

SilverBullet 作为开源自托管 Markdown 知识库，默认支持本地 Shell 后端与可选认证；自托管用户常将其直接监听 0.0.0.0 且未关闭 SB_SHELL_BACKEND=local 或使用弱口令，导致笔记泄露甚至宿主机远程命令执行。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 B 评 PASS_WITH_MINOR：指出 parse_env 对单引号内反斜杠做了转义、未剥离多空格/Tab 行内注释，且未对 SB_HOSTNAME='[::1]' 去除方括号导致 IPv6 回环误报。
4. **V3（修复与复验）**：重构 parse_env 保持单引号字面语义并仅在双引号内处理转义，使用正则剥离行内注释，并在主机名判定中剥离方括号（strip('[]')），自测与边界回归全部通过（insecure=6, hardened=0）。

## 运行方式

运行 `python3 audit_silverbullet.py --self-test` 执行内置自测，或 `python3 audit_silverbullet.py path/to/.env --json` 输出结构化审计结果。

## 权威参考资料

- [SilverBullet Docs — Configuration & Environment Variables](https://silverbullet.md/Install/Configuration)
- [SilverBullet GitHub Repository](https://github.com/silverbulletmd/silverbullet)
- [OWASP Cheat Sheet Series — Authentication & Shell Injection](https://cheatsheetseries.owasp.org/)
