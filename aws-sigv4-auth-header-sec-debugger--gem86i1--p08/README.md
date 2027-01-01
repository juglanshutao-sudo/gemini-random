# AWS SigV4 Authorization Header & Presigned URL 离线安全调试器

- **项目编号**：`aws-sigv4-auth-header-sec-debugger--gem86i1--p08`（批次 `20270101-gem-86i1` / 槽位 `P08`）
- **分类**：C · 真实运维需求与离线安全审计工具
- **状态**：已完成（V3）｜独立评审数：1
- **入口文件**：`index.html`

## 简介
纯本地零上传的 AWS Signature Version 4 离线调试与安全审计页面，解析 Authorization Header 与 S3/API Gateway Presigned URL，检验算法、Credential Scope、SignedHeaders 大小写与完整性、X-Amz-Date/Expires 合法性及 AKIA/ASIA 凭证风险。

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 1 名独立只读评审。
- **V3**：根据独立评审修复 HIGH 级 DOM XSS：新增完整 escHtml 对 kv 与 res 全部动态输出转义；为 new URL() 增加 try/catch；校验 X-Amz-Expires 为 1–604800 整数及 X-Amz-Date 格式；规范化 SignedHeaders 小写并告警大写头；完整捕获非十六进制 Signature。已通过 Node VM XSS 与畸形输入复验。

## 权威参照（≥ 3 项）
- [AWS General Reference — Signature Version 4 Signing Process](https://docs.aws.amazon.com/general/latest/gr/signature-version-4.html)
- [Amazon S3 — Authenticating Requests: Using Query Parameters (Presigned URLs)](https://docs.aws.amazon.com/AmazonS3/latest/API/sigv4-query-string-auth.html)
- [AWS IAM Best Practices — Temporary Security Credentials (STS)](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
