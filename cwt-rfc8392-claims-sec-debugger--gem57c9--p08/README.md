# RFC 8392 CBOR Web Token (CWT) 与 COSE 声明离线安全调试器

- **项目编号**：`cwt-rfc8392-claims-sec-debugger--gem57c9--p08`（批次 `20261231-gem-57c9` · 槽位 `P08`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成
- **真实需求证据**：IoT 与边缘认证广泛采用 RFC 8392 CWT/COSE 令牌，但离线解析常面临畸形 CBOR 崩溃、重复 Map 键歧义、未保护头算法降级、布尔型时间戳绕过与 kid 路径/SQL 注入等高危隐患。

## 简介

零依赖 Python CLI，内置安全加固的 RFC 8949 CBOR 解码器与 RFC 8392/9052 CWT/COSE 安全规则引擎（`CWT-001`~`CWT-014`），支持 hex/base64url 令牌离线检查标签封装、未保护/冲突算法头、弱算法、短签名、kid 注入、过期与超长 TTL、布尔时间戳伪造及缺失 iss/aud。

## 核心说明与复现

- 运行自测：`python3 audit_cwt.py --self-test`（含 6 项畸形 CBOR 与布尔/冲突头对抗回归测试）
- 离线调试令牌：`python3 audit_cwt.py --hex <HEX> --json` 或 `--b64 <BASE64URL>`

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：完整闭环独立评审员 B 的 FAIL 整改项：(1) 为 float32/float64 添加截断边界检查；(2) 捕获非法 UTF-8 转为 CBORError；(3) 拒绝不可哈希及重复 CBOR Map 键（RFC 8949 §5.6）；(4) 排除 bool 伪装 int 的 exp/nbf/iat；(5) 检测 protected 与 unprotected 双重冲突 alg 头；(6) CLI 优雅捕获 CBORError/ValueError 并返回退出码 2；(7) 新增 6 项对抗性回归用例全部通过。

## 参考资料

- [IETF RFC 8392 — CBOR Web Token (CWT)](https://datatracker.ietf.org/doc/html/rfc8392)
- [IETF RFC 9052 — CBOR Object Signing and Encryption (COSE): Structures and Process](https://datatracker.ietf.org/doc/html/rfc9052)
- [IETF RFC 8949 — Concise Binary Object Representation (CBOR)](https://datatracker.ietf.org/doc/html/rfc8949)
