# POSIX 5-Field Cron Expression Validator & Next-Fire Simulator

- **项目编号**：`cron-next-fire-validator--gem15b4--p08`（批次 `20261230-gem-15b4` / 槽位 `P08`）
- **分类**：C · 工程审计与开发工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介
Offline browser-based POSIX 5-field Cron parser, validator, and next-fire schedule simulator enforcing strict decimal integer parsing, upfront impossible-date rejection (e.g., Feb 31), POSIX DOM/DOW OR-semantics, and a 45-year leap-day search horizon.

## 真实需求证据
DevOps and backend engineers frequently debug subtle cron scheduling outages caused by POSIX day-of-month/day-of-week OR semantics, leap-year Feb 29 schedules, or malformed range/step tokens; an offline browser validator avoids pasting internal job schedules into third-party websites.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Enforced strict /^\d+$/ integer parsing (rejecting '', '1e1', '0x10', '1-2-3'), added upfront impossible calendar-date detection (e.g., Feb 31), and expanded search horizon to 45 years so '0 0 29 2 *' reliably returns 10 leap-day fires.

## 权威参考
- [IEEE Std 1003.1 (POSIX.1) — crontab Specification](https://pubs.opengroup.org/onlinepubs/9699919799/utilities/crontab.html)
- [Vixie Cron (man 5 crontab) — Field Semantics & DOM/DOW Union Rule](https://man7.org/linux/man-pages/man5/crontab.5.html)
- [Crontab.guru — Interactive Cron Schedule Reference](https://crontab.guru/)
