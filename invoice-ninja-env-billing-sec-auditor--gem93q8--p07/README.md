# Invoice Ninja .env Laravel 计费系统离线安全配置审计器

- **项目编号**：`invoice-ninja-env-billing-sec-auditor--gem93q8--p07`（批次 `20270101-gem-93q8` / 槽位 `P07`）
- **类别**：`C` — 真实运维安全配置审计与协议调试器
- **入口文件**：`audit_invoice_ninja.py`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

针对自托管 Invoice Ninja v5 (.env) 的离线安全审计工具（12 项规则：APP_DEBUG、Laravel AES-256-CBC base64 APP_KEY、数据库密码、HTTPS/TRUSTED_PROXIES、PhantomJS/Snappdf 凭据与重复键检测），自测不安全样例 0 分（12 项告警）、加固样例 100 分。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：修复 Reviewer A 指出的 3 项边界：双引号 .env 值规范转义 \n/\r/\t/\"/\\/\$ 并检测未闭合引号与尾随垃圾字符、DB_PASSWORD 检查前 .strip() 防止 12 空格绕过、原始非 base64 APP_KEY 增加字符多样性 (≥8 不同字符) 校验。

## 真实权威参照

- [Invoice Ninja v5 Official Self-Host .env Documentation](https://invoiceninja.github.io/en/env-variables/)
- [Invoice Ninja GitHub Repository](https://github.com/invoiceninja/invoiceninja)
- [Laravel Security & Encryption Configuration Guide](https://laravel.com/docs/encryption)
