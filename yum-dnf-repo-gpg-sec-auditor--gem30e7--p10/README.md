# RHEL/Fedora YUM/DNF 仓库配置（.repo）GPG 与 TLS 安全审计器

- **项目编号**: `yum-dnf-repo-gpg-sec-auditor--gem30e7--p10`
- **所属批次**: `20261230-gem-30e7` (`P10`)
- **类别**: `C` — 真实工程安全与策略合规离线审计工具
- **入口文件**: `yum_repo_auditor.py`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `是`

## 简介

面向 RHEL/CentOS/Fedora 运维安全基线需求，静态审计 /etc/yum.repos.d/*.repo 中的 gpgcheck=0、repo_gpgcheck=0、sslverify=0、明文 http/ftp baseurl/mirrorlist/metalink 及缺失/明文 gpgkey 风险，支持多行缩进续行与节内最后生效语义。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #2 发现 MAJOR（行内 #/; 注释绕过、多行 baseurl/gpgkey 续行丢失与 userinfo 主机名绕过）：V3 已全部修复并通过含对抗用例的 3/3 自测复验。

## 权威参考资料

- [DNF Configuration Reference (dnf.conf(5))](https://dnf.readthedocs.io/en/latest/conf_ref.html)
- [CIS Red Hat Enterprise Linux 9 Benchmark (Ensure gpgcheck is globally activated)](https://www.cisecurity.org/benchmark/red_hat_linux)
- [Red Hat Security: Verifying RPM Package Signatures with GPG](https://access.redhat.com/articles/3359321)
