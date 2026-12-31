# Garage 分布式 S3 对象存储 garage.toml 安全与高可用审计器

- **项目编号**：`garage-toml-s3-sec-auditor--gem64k7--p06`
- **所属批次**：`20261231-gem-64k7`（槽位 `P06`）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **状态**：已完成（V3）
- **入口文件**：`audit_garage.py`

## 项目概述

基于 Python 标准库 tomllib 与 ipaddress 的 Garage garage.toml 安全与韧性审计器，覆盖 GRG-001 至 GRG-010 共 10 条规则，检验 32 字节密钥熵、通配绑定、副本因子与 fsync/引擎配置。

## 真实需求证据

轻量分布式 S3 引擎 Garage 在多节点自托管部署中常见弱/占位 rpc_secret、公网直曝 Admin/S3 明文端口、单副本 replication_factor=1、禁用 fsync 及沿用已弃用 sled 引擎导致数据损坏或越权风险，需要自动化配置体检工具。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS_WITH_FIXES：指出 _is_wildcard 漏报 [::0]/:3900，GRG-001 未检验 64 位十六进制字符多样性（如全 'a'），GRG-003 注释与 <2 阈值不一致，且 main() 未捕获文件/TOML 异常。
- **V3**：已采用 ipaddress.is_unspecified 精确判定通配绑定，GRG-001 新增十六进制熵多样性检查（>=8 个不同字符，拦截 "a"*64），统一 GRG-003 注释与 <2 逻辑并捕获 OSError/TOMLDecodeError，--self-test 全通过（insecure=10/score=0, hardened=0/score=100）。

## 参考资料

- [Deuxfleurs — Garage S3 Configuration File Reference](https://garagehq.deuxfleurs.fr/documentation/reference-manual/configuration/)
- [Deuxfleurs — Garage Production Deployment & Security Guide](https://garagehq.deuxfleurs.fr/documentation/cookbook/)
- [NIST SP 800-132 / Cryptographic Key Entropy Best Practices](https://csrc.nist.gov/publications/detail/sp/800-132/final)
