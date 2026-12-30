# P06 — Harbor (harbor.yml) 镜像仓库 TLS 与密钥安全配置审计器

- **项目 ID**：`harbor-yml-registry-sec-auditor--gem34c1--p06`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`C`（安全配置审计与协议合规工程工具）
- **入口文件**：`harbor_auditor.py`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

静态审计 Harbor 私有镜像仓库 harbor.yml，检测 HTTPS 证书缺失、空/弱/默认 harbor_admin_password 与 database.password、明文 HTTP external_url、Trivy 漏洞库停更/ignore_unfixed/insecure 与 internal_tls 关闭。

## 真实需求证据

企业私有镜像仓库部署 Harbor 时，沿用默认密码 Harbor12345、遗漏 internal_tls 或关闭 Trivy 扫描更新易导致供应链镜像投毒与凭据泄露。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`harbor_auditor.py`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #2 指出 3 项 MINOR：空密码未被 HARBOR-002/003 告警、$UPPER 形态明文可能绕过 ENV_REF_RE，且 trivy.ignore_unfixed 尚未落地检测。
- **V3**：V3 收紧 ENV_REF_RE 至 ${VAR}、补齐空密码与 trivy.ignore_unfixed 审计，复验 --self-test 2/2 PASSED。

## 权威参照

- [Harbor Official Documentation — Configure harbor.yml](https://goharbor.io/docs/main/install-config/configure-yml-file/)
- [Harbor Security & Internal TLS Configuration](https://goharbor.io/docs/main/install-config/configure-internal-tls/)
- [CIS Docker & Container Supply Chain Security](https://www.cisecurity.org/benchmark/docker)
