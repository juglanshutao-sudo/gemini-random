# RFC 6265 / 6265bis Set-Cookie 安全响应头离线解析与加固调试器

- **项目编号**：`rfc6265-set-cookie-sec-debugger--gem93q8--p08`（批次 `20270101-gem-93q8` / 槽位 `P08`）
- **类别**：`C` — 真实运维安全配置审计与协议调试器
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

离线交互式 Set-Cookie 安全审计与重写工具，内置 16 条 RFC 6265/6265bis/CHIPS 规则（__Host-/__Secure- 前缀约束、SameSite=None+Secure、Partitioned、Max-Age 400 天上限、HttpOnly 与敏感会话名启发式检测），一键生成加固响应头。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：修复 Reviewer B 指出的 5 项边界：支持引号感知的分号拆分、拒绝空 Max-Age=、用 hasOwnProperty 判定 Secure/HttpOnly/Partitioned 属性存在性、修复空 cookie 名推荐头前缀及 Path='' 空串显示。

## 真实权威参照

- [IETF RFC 6265: HTTP State Management Mechanism](https://datatracker.ietf.org/doc/html/rfc6265)
- [IETF draft-ietf-httpbis-rfc6265bis: Cookies: HTTP State Management Mechanism](https://datatracker.ietf.org/doc/html/draft-ietf-httpbis-rfc6265bis)
- [MDN Web Docs: Set-Cookie & Cookies Having Independent Partitioned State (CHIPS)](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie)
