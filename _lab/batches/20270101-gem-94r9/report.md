# Gemini Random 批次验收报告 — `20270101-gem-94r9`（第 94 批）

- **批次编号**：`20270101-gem-94r9`（标签 `gem94r9`，工作分支 `batch/20270101-gem-94r9`）
- **完成时间**：2027-01-01T18:45:00+09:00
- **仓库累计进度**：**1,504 / 1,504 项目**（94 批次全量通过合规校验 `0 errors`）
- **本批硬性配额核验**：
  - 全新项目数：**16 / 16**（与历史 1,488 项零重叠）
  - 探索性研发项目：**4 / 4**（P11 `有条件成立`、P12 `成立`、P13 `部分成立`、P15 `有条件成立`，均完成 12 种子配对 t 检验 `df=11, t_crit=2.201` 与图表视觉复核）
  - 真实需求证据项目：**5 / 4+**（P05 Redpanda、P06 APISIX、P07 Valkey、P08 OCSP RFC 6960、P10 docker-mailserver）
  - 真实权威参照：**48 条**（每项目严格 ≥ 3 条）
  - 独立子智能体评审：**24 次**（3 名只读独立评审分别覆盖 11/9/4 个项目，探索项目每项 3 评，普通项目每项 1 评；10 项实质 V3 修复全部应用并复测通过）

## 本批 16 项交付清单

| 槽位 | 项目 ID | 项目名称 | 分类 | 类型 / 结论 | 独立评审 |
| :--- | :--- | :--- | :---: | :--- | :---: |
| P01 | `chrysanthemum-polar-harmonic-studio--gem94r9--p01` | 菊花极坐标谐波曲线 (Temple Fay Chrysanthemum Curve) 弧长与面积交互工作室 | A | 标准研发 | 1 |
| P02 | `nephroid-caustic-catacaustic-studio--gem94r9--p02` | 肾形线焦散 (Nephroid Catacaustic) 六次隐式方程与平行光反射包络工作室 | A | 标准研发 | 1 |
| P03 | `doubleback-4x4-region-loop-puzzle-lab--gem94r9--p03` | Double Back 4×4 区域双进双出单回路谜题与唯一解求解实验室 | B | 标准研发 | 1 |
| P04 | `pencils-4x4-tip-body-puzzle-lab--gem94r9--p04` | Pencils 4×4 铅笔笔尖-笔身面积约束逻辑谜题与唯一解实验室 | B | 标准研发 | 1 |
| P05 | `redpanda-yaml-broker-sec-auditor--gem94r9--p05` | Redpanda (redpanda.yaml) 分布式流代理安全配置审计器 | C | 真实需求 | 1 |
| P06 | `apisix-yaml-gateway-sec-auditor--gem94r9--p06` | Apache APISIX (config.yaml) API 网关安全配置审计器 | C | 真实需求 | 1 |
| P07 | `valkey-conf-cache-sec-auditor--gem94r9--p07` | Valkey (valkey.conf) 内存数据库安全配置审计器 | C | 真实需求 | 1 |
| P08 | `ocsp-rfc6960-stapling-sec-debugger--gem94r9--p08` | OCSP (RFC 6960) 证书吊销响应与 TLS Must-Staple 离线安全调试器 | C | 真实需求 | 1 |
| P09 | `eichhorn-linz-1998-jerk-chaos-lab--gem94r9--p09` | Eichhorn-Linz (1998) 三阶 Jerk 混沌动力学与 Lyapunov 实验室 | A | 标准研发 | 1 |
| P10 | `docker-mailserver-env-sec-auditor--gem94r9--p10` | docker-mailserver (mailserver.env) 自建邮件服务器安全配置审计器 | C | 真实需求 | 1 |
| P11 | `rendezvous-hrw-vs-ring-modulo-jump-hash-lab--gem94r9--p11` | Rendezvous (HRW) 哈希 vs 一致性哈希环 / Jump / 取模分片 12 种子对照实验 | D | 探索研发（`有条件成立`） | 3 |
| P12 | `arc-cache-vs-lru-lfu-fifo-eviction-lab--gem94r9--p12` | ARC 自适应替换缓存 vs LRU / LFU / FIFO 扫描污染与相位漂移 12 种子对照实验 | D | 探索研发（`成立`） | 3 |
| P13 | `sieve-sundaram-vs-eratosthenes-segmented-trial-lab--gem94r9--p13` | Sundaram 素数筛 vs 埃拉托色尼（全量/奇数优化）/ 分段筛 / 试除法 12 种子基准实验 | D | 探索研发（`部分成立`） | 3 |
| P14 | `cai-2007-four-wing-chaos-lab--gem94r9--p14` | Cai (2007) 四翼三维混沌吸引子与 Lyapunov 指数交互实验室 | A | 标准研发 | 1 |
| P15 | `sliding-window-log-vs-fixed-token-leaky-ratelimit-lab--gem94r9--p15` | 滑动窗口日志限流 vs 固定窗口 / 令牌桶 / 漏桶 GCRA 边界突发 12 种子对照实验 | D | 探索研发（`有条件成立`） | 3 |
| P16 | `ring-buffer-spsc-lockfree-queue-engine--gem94r9--p16` | 2 的幂掩码单生产者单消费者 (SPSC) 环形缓冲区队列引擎 | E | 标准研发 | 1 |

## 探索研发核心实证结论（12 种子配对 t 检验，df=11, t_crit=2.201）

1. **P11 Rendezvous (HRW) 哈希（`有条件成立`）**：负载 CV=0.0661 显著优于 150 虚拟节点哈希环（0.1107, `t=-17.52`），内部节点移除迁移率 3.13% 贴合理论最优 1/N=3.125% 并远胜 Jump 重编号（59.16%, `t=-335.56`）与取模（96.92%）；但 O(N) 扫描延迟为哈希环 21.5x（23.09 vs 1.07 μs/key），超出 5x 阈值。
2. **P12 ARC 自适应缓存（`成立`）**：扫描污染下 ARC 命中率 75.13% 显著击败 LRU（65.13%, `+10.00pp, t=264.88`）且与 LFU 持平；相位漂移下 ARC（93.18%）显著击败 LFU（61.71%, `+31.47pp, t=38.92`），相对 LRU（93.40%）仅差 `-0.22pp`（`t=-5.25`，在 1.5pp 容差内）。
3. **P13 Sundaram 素数筛（`部分成立`）**：5 种实现 12 种子素数集完全一致；Sundaram（5.74ms）因数组减半显著快于全量埃氏筛（8.63ms, `0.67x, t=-8.97`），但与内存对齐的奇数埃氏筛（5.16ms）统计无显著差异（`n.s., t=+1.59, |t|<=2.201`），全部筛法大幅快于试除法（103.9ms）。
4. **P15 滑动窗口日志限流（`有条件成立`）**：跨窗口边界突发下 SlidingLog 与 LeakyGCRA（`burst_tol=5`）均实现 0.0% 滚动 1 秒超限，显著优于固定窗口（75.0%, `t=-13.58`）与令牌桶（30.3%, `t=-16.79`），但每键状态槽位达 50 vs 2（25.0x 内存）且延迟为 2.16x（`t=+1.26`）。

## V3 独立评审关键修复摘要

- **P04**：前端校验补齐单支笔身最多 1 个数字提示（与 Python 验证器严格对齐），修正过期注释。
- **P06**：修复弱 TLS 尾空格漏检（改为词元集合匹配），补齐缺失 `admin_key` 检测、大小写无关 `http://` 检查与 `prefixlen <= 8` 宽泛 CIDR 告警。
- **P07**：修复存在其他密码用户时漏检启用态 `nopass` 用户的 ACL 绕过漏洞，补齐 TLS 证书/私钥检查、`requirepass < 20` 阈值与 `rename-command <CMD> ""` 空串校验。
- **P08**：新增 `escHtml()` 全面转义 DOM 输出消除 XSS，校验非法 `refTimeIso`，扩展弱签名 OID，新增空 `responses`、`thisUpdate > now`、`nextUpdate < thisUpdate` 与 DER 不定长 `0x80` 拒绝逻辑。
- **P09**：同步页面 `LYAP_REF` 为离线实测最大 Lyapunov 指数（+0.01262 / +0.02488 / +0.04374）并在 UI 展示。
- **P10**：增强 `.env` 解析器支持 `export` 前缀与引号感知行内 `#` 注释。
- **P11 / P12 / P13 / P15**：补齐 `P12/P15` 逐种子 `records` 落盘，彻底修正 `P13` 结论与复杂度自相矛盾并增加标准差误差棒与 `n.s.` 标注，提升 `P11` 脚注间距与 `3.125%` 理论线，全量复测与图表视觉验收零问题。
