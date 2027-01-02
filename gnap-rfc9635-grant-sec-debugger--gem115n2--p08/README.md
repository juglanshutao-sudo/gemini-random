# GNAP (IETF RFC 9635) 授权请求与密钥证明安全离线调试器

- **项目编号**：`gnap-rfc9635-grant-sec-debugger--gem115n2--p08`
- **所属批次**：`20270102-gem-115n2`（Slot `P08`）
- **类别**：C. 真实需求安全审计与协议调试器
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

依据 IETF RFC 9635（Grant Negotiation and Authorization Protocol）离线审计 Grant Request JSON：校验 client.key.proof（httpsig/jwsd/jws/mtls）及公钥绑定、JWK 私钥参数泄漏、弱算法、bearer 降级、通配权限与回调 nonce/hash 安全。

## 复现与验证

```bash
Node VM 校验 escHtml XSS 转义与 8 条 RFC 9635 审计规则
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审 B 意见：修复 CRITICAL 级 DOM XSS（新增 escHtml 转义所有告警与异常输出），在 GNAP-01 强制非 mtls 证明携带 jwk/cert，在 GNAP-02 补全 RSA CRT 参数 dp/dq/qi，在 GNAP-03 统一大写校验 HS*，并在 GNAP-04/05 补充空对象守卫，通过 Node VM 全量复验。

## 权威参照（≥3）

- [IETF RFC 9635 — Grant Negotiation and Authorization Protocol (GNAP)](https://www.rfc-editor.org/rfc/rfc9635)
- [IETF RFC 9421 — HTTP Message Signatures](https://www.rfc-editor.org/rfc/rfc9421)
- [IETF RFC 7517 — JSON Web Key (JWK) Private Parameter Definitions](https://www.rfc-editor.org/rfc/rfc7517)
