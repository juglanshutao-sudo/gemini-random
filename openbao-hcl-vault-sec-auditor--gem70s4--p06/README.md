# P06 · OpenBao HCL/JSON 密钥库服务端配置安全审计器

- **项目 ID**：`openbao-hcl-vault-sec-auditor--gem70s4--p06`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：C · 真实需求安全配置审计、协议调试与工程工具
- **入口文件**：`audit_openbao.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是

## 项目概述

面向开源密钥管理服务 OpenBao（Linux Foundation 托管）的 HCL/JSON 双格式服务端配置静态审计器，覆盖 8 条生产加固规则（tls_disable、弱 TLS 版本、disable_mlock、raw_storage_endpoint、明文 api_addr/cluster_addr、未认证 metrics、通配符 UI 暴露）。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 extract_blocks 未追踪字符串引号内花括号、_parse_kv_pairs 不支持转义引号、LOCAL_HOSTS 含空串、BAO-008 遗漏 [::]/::/:port 通配地址及 main() 缺少异常捕获。
- **V3**：在块提取器中加入引号/转义状态机、支持转义字符串反转义、清理 LOCAL_HOSTS 空串、补全 IPv6/缺省通配地址识别并捕获解析/IO 异常；--self-test（HCL 8 漏洞 / 0 误报 / JSON 2 漏洞）及边界测试全通过。

## 权威参考参照

- [OpenBao Official Documentation — Server Configuration](https://openbao.org/docs/configuration/)
- [OpenBao GitHub Repository (openbao/openbao)](https://github.com/openbao/openbao)
- [OpenBao Production Hardening Guidelines](https://openbao.org/docs/concepts/production-hardening/)
