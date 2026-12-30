# RFC 9116 security.txt 漏洞披露策略离线调试与合规审计器

- **项目编号**: `security-txt-rfc9116-policy-debugger--gem30e7--p08`
- **所属批次**: `20261230-gem-30e7` (`P08`)
- **类别**: `C` — 真实工程安全与策略合规离线审计工具
- **入口文件**: `index.html`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `是`

## 简介

面向企业安全团队维护 /.well-known/security.txt 的实际运维需求，提供零依赖浏览器端 RFC 9116 合规检查：强制 Contact/Expires、RFC 3339 历法日期与过期检测、单值重复检查、Canonical/Policy HTTPS 主机校验、BCP 47 语言标签与 PGP Clearsign 结构检查。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #1 发现 MINOR（2027-02-30 历法滚动未拦截、未闭合 PGP 块与空主机 https://）：V3 已增加 UTC 历法一致性校验、PGP 未闭合错误报告与非空主机正则，并通过 Node vm.Script 校验。

## 权威参考资料

- [IETF RFC 9116: A File Format to Aid in Security Vulnerability Disclosure](https://www.rfc-editor.org/rfc/rfc9116)
- [IETF RFC 3339: Date and Time on the Internet: Timestamps](https://www.rfc-editor.org/rfc/rfc3339)
- [securitytxt.org Official Specification & Generator](https://securitytxt.org/)
