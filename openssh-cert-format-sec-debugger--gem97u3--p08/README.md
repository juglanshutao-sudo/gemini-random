# OpenSSH Certificate (PROTOCOL.certkeys) 离线二进制解码与安全审计器

- **项目编号**：`openssh-cert-format-sec-debugger--gem97u3--p08`
- **所属批次**：`20270101-gem-97u3`（槽位 `P08`，分类 `C` · 真实生态配置与协议离线安全审计工具）
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：`V3 已完成`

## 核心摘要

零依赖浏览器端 OpenSSH 证书二进制线格式（RFC 4251 / PROTOCOL.certkeys）解析与安全审计工具，支持 ssh-ed25519/rsa/ecdsa 证书解码，审计 SSH-001~SSH-008（永久/倒置/过期/超长有效期、空或通配 Principals、root 特权、缺少 source-address、Agent/Port 转发与 serial=0）。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应独立评审（B）：新增 escHtml 防 XSS；parseNameValueMap 改用 Object.create(null) 并校验 inner.eof()；校验头部 keyType 一致性与末尾多余字节；补齐倒置有效期（vb<va）、过期检测与通配 '*' principals；Node VM 复验通过（高危 1 分，加固 100 分）。

## 权威参照（≥ 3 项）

- [OpenSSH PROTOCOL.certkeys Official Specification](https://cvsweb.openbsd.org/src/usr.bin/ssh/PROTOCOL.certkeys?annotate=HEAD)
- [RFC 4251 — The Secure Shell (SSH) Protocol Architecture (Data Types)](https://datatracker.ietf.org/doc/html/rfc4251)
- [OpenSSH ssh-keygen(1) Manual — Certificates & KRL](https://man.openbsd.org/ssh-keygen)
