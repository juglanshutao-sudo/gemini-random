# Envoy XFCC (X-Forwarded-Client-Cert) mTLS 信任边界调试器

- **项目 ID**: `xfcc-mtls-envoy-header-sec-debugger--gem109g6--p08`
- **批次 / 槽位**: `20270102-gem-109g6` / `P08`
- **类别**: `C` (自托管与协议安全审计)
- **入口文件**: `index.html`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

离线解析与安全审计 Envoy Proxy `X-Forwarded-Client-Cert` (XFCC) mTLS 请求头的单页调试工具（XFCC-001~XFCC-007），支持引号转义切分、多跳逗号元素伪造检测（APPEND_FORWARD 风险）、64 位十六进制 SHA-256 摘要校验与 SPIFFE URI 身份核验。

## 真实需求证据

Envoy 与 Istio 服务网格生产安全事故中多次出现边缘代理使用 APPEND_FORWARD 而非 SANITIZE_SET 导致客户端伪造前导 XFCC 元素绕过 mTLS 鉴权的真实信任边界漏洞。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审 CRITICAL 修复：新增 escHtml() 对 renderUI() 全部字段与告警信息执行 HTML 实体转义以彻底消除 DOM XSS；修正单字符引号长度判断并在 parseXfcc 中透传分号切分未闭合引号错误。

## 权威参照

- [Envoy Proxy Documentation: X-Forwarded-Client-Cert (XFCC)](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/headers#x-forwarded-client-cert)
- [SPIFFE Specification: SPIFFE ID and Trust Domain](https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE-ID.md)
- [OWASP Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
