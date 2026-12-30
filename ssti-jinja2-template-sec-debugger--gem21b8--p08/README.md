# Jinja2 服务端模板注入 (SSTI) 离线检测与安全沙箱调试器

- **项目 ID**：`ssti-jinja2-template-sec-debugger--gem21b8--p08`
- **所属批次**：`20261230-gem-21b8`（槽位 `P08`）
- **分类**：C — 安全审计与配置治理
- **定位与评审**：含真实需求证据（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

交互式离线 Jinja2 SSTI 载荷静态检测与修复对照调试器，涵盖 MRO/魔术属性链、危险内置对象（config/lipsum/cycler/namespace）、字符串拼接绕过、算术探针与沙箱安全渲染建议。

## 真实需求证据

服务端模板注入（SSTI）在 Python/Flask/Jinja2 Web 应用中常导致直接远程代码执行（RCE）或密钥配置泄露，离线载荷审计与安全参数化对照工具可辅助研发与安全评审快速识别高危模板模式。

## 运行与验证

在浏览器打开 `index.html` 即可离线检测与演练 Jinja2 模板载荷。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1 发现 MAJOR 漏报：未识别裸 {{ config }} 或 config['SECRET_KEY'] 访问、遗漏 {{ 7+7 }} 与 {{ 7*'7' }} 经典算术/乘法探针、未检测用 ~ 或 + 拼接双下划线魔术属性的绕过载荷。
- **V3**：扩展 SSTI-005（覆盖裸 config 及下标访问）、SSTI-006（检测 ~/+ 字符串拼接魔术属性绕过）与 SSTI-007（覆盖 + 与 7*'7' 探针），Node.js 语法校验 PASS。

## 权威参照

- [PortSwigger Web Security Academy — Server-Side Template Injection](https://portswigger.net/web-security/server-side-template-injection)
- [Jinja2 Official Documentation — SandboxedEnvironment](https://jinja.palletsprojects.com/en/stable/sandbox/)
- [OWASP — Testing for Server-Side Template Injection (WSTG-INPV-18)](https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/07-Input_Validation_Testing/18-Testing_for_Server-Side_Template_Injection)
