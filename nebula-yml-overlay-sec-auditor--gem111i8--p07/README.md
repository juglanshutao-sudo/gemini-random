# Slack Nebula (config.yml) 覆盖网络离线安全策略审计器 CLI

- **项目 ID**: `nebula-yml-overlay-sec-auditor--gem111i8--p07`
- **所属批次**: `20270102-gem-111i8`（槽位 `P07`，类别 `C · 离线安全审计与配置调试工具`）
- **入口文件**: `audit_nebula.py`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

纯 Python 离线 YAML 子集审计器，针对 Nebula config.yml 检查防火墙全端口/全主机放行（含 0-65535 与 1-65535）、Go 风格空主机监听（:port）、CA 证书吊销列表（blocklist）、加密套件（aes/chachapoly）与 lighthouse 暴露等 9 项安全规则。

## 真实需求证据

Nebula（GitHub 15k+ Stars）广泛用于跨云零信任内网互联，配置中 firewall.inbound 误用 port: any / 0-65535 + host: any、明文关闭加密（cipher/unsafe_routes）、缺失 CRL 吊销列表或静态密钥硬编码易导致全网横向移动风险。

## 运行与自测

```bash
python3 audit_nebula.py --self-test
```

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（B）给出 MINOR_FIX：指出 NEB002 未识别 Go 风格空主机监听（如 :2222）且 NEB001 未将 0-65535 / 1-65535 全端口段等同于 any。
- **V3**: 在 NEB002 增加 :port 识别并在 NEB001 扩展 0-65535/1-65535 全端口区间检测，复跑 --self-test 全项 PASS（secure_score=100, insecure_findings=9）。

## 权威参照（≥ 3 条）

- [Defined Networking — Nebula Configuration & Firewall Reference](https://nebula.defined.net/docs/config/)
- [SlackHQ / Nebula GitHub Repository — Security & PKI Model](https://github.com/slackhq/nebula)
- [NIST SP 800-207 — Zero Trust Architecture](https://csrc.nist.gov/publications/detail/sp/800-207/final)
