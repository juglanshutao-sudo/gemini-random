# age v1 加密文件头与接收者 Stanza 离线安全调试器

- **项目 ID**: `age-encryption-header-sec-debugger--gem110h7--p08`
- **批次**: `20270102-gem-110h7`（槽位 `P08`，类别 `C · 真实需求安全审计与工程排障`）
- **入口文件**: `index.html`
- **探索研发项目**: 否
- **真实需求证据**: 是
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

100% 本地离线运行的 age-encryption.org/v1 ASCII 文件头解析与规范审计网页工具（14 条规则 AGE-001~AGE-014），精确校验版本号、X25519/scrypt/ssh-ed25519/ssh-rsa stanza 结构、scrypt 混用禁令、弱工作因子（<2^18）、规范无填充 Base64 尾比特为 0 与 64 列折行规则。

## 真实需求证据

真实需求证据：FiloSottile/age 与 SOPS/age-plugin 开发者在调试自研封装或排查跨实现解密失败时，常遇到非规范 Base64 尾比特非零、stanza 末行恰好 64 字符未补空行、或 scrypt 与多接收者混用等难以肉眼定位的规范违例。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据独立评审修复：在 b64ByteLen 中强制检验 rem=2（低 4 比特=0）与 rem=3（低 2 比特=0）的规范无填充 Base64 尾比特约束；新增 stanza 末行长度 ===64 时触发 AGE-005 告警；同步修正内置合法样本并通过 Node VM 全项复验。

## 权威参照（≥3）

- [age-encryption.org/v1 Official Specification (C2SP/C2SP)](https://github.com/C2SP/C2SP/blob/main/age.md)
- [FiloSottile/age Reference Implementation in Go](https://github.com/FiloSottile/age)
- [RFC 4648: The Base16, Base32, and Base64 Data Encodings](https://datatracker.ietf.org/doc/html/rfc4648)
