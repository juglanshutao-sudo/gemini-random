# Linux CUPS 打印服务（cupsd.conf）网络暴露与安全策略审计器

- **项目编号**: `cupsd-print-spooler-sec-auditor--gem30e7--p06`
- **所属批次**: `20261230-gem-30e7` (`P06`)
- **类别**: `C` — 真实工程安全与策略合规离线审计工具
- **入口文件**: `cupsd_auditor.py`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `是`

## 简介

针对 CVE-2024-47176 等 CUPS 网络暴露攻击面，离线审计 /etc/cups/cupsd.conf 中的通配符 Listen/Port、Browsing/BrowseAllow 广播、DefaultAuthType None、公网 WebInterface、弱 DefaultEncryption 及 /admin 管理路径放行风险。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #2 发现 MAJOR（行内注释绕过、/admin/ 尾部斜杠绕过、Allow from @LOCAL 漏报与回环 Listen 误报）：V3 全部修复并通过 ipaddress 回环解析、LocationMatch 归一化与对抗自测复验。

## 权威参考资料

- [OpenPrinting CUPS cupsd.conf(5) Documentation](https://openprinting.github.io/cups/doc/man-cupsd.conf.html)
- [NVD CVE-2024-47176 (cups-browsed Exposure Advisory)](https://nvd.nist.gov/vuln/detail/CVE-2024-47176)
- [CIS Benchmark: Ensure CUPS is not installed or properly hardened](https://www.cisecurity.org/benchmark/ubuntu_linux)
