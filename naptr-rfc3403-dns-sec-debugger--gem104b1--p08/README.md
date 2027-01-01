# DNS NAPTR (RFC 3403) 正则重写与安全基线交互调试器

- **项目 ID**：`naptr-rfc3403-dns-sec-debugger--gem104b1--p08`
- **批次 / 槽位**：`20270102-gem-104b1` / `P08`
- **分类**：C · 安全配置审计与协议调试
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

浏览器端 RFC 3403 NAPTR 记录解析、order/preference 排序、AUS 重写仿真与 10 项安全审计工具；V3 修复合规 SIP 预设转义符缺陷（\+81）、改用支持反斜杠转义的分隔符扫描器、收敛 ReDoS 正则误报并在 URI 协议检查前执行 trim。

## 真实需求证据

VoIP/ENUM/SIPS 运维中 DNS NAPTR 记录的 regexp 替换规则易因 order/preference 排序错误、regexp/replacement 互斥违规、恶意 URI scheme（javascript:/data:）或灾难性回溯 ReDoS 正则引发解析器 DoS 或路由劫持。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 B（MAJOR_FIX）：发现合规 SIP 预设中 '\+81' 少一层转义导致自身报 NAPTR-009、简单 split(delim) 破坏转义分隔符 '\!'、ReDoS 正则误杀良性 '^.*foo.*$' 且 subst 前导空格可绕过危险协议检查。
- **V3 修复与复验**：修复预设为 '\\+81'、实现转义感知状态机拆分器、精准匹配嵌套量词/分支量词 ReDoS 并在协议检测前对 subst.trim()；Node VM 全套回归测试全部 PASS。

## 权威参照（≥3）

- [IETF RFC 3403 — Dynamic Delegation Discovery System (DDDS) Part Three: DNS Database](https://datatracker.ietf.org/doc/html/rfc3403)
- [IETF RFC 3263 — Session Initiation Protocol (SIP): Locating SIP Servers](https://datatracker.ietf.org/doc/html/rfc3263)
- [OWASP — Regular Expression Denial of Service (ReDoS)](https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS)
