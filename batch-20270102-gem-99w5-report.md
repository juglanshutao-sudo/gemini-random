# Gemini Random 自主研发实验室 — 第 99 批次（`20270102-gem-99w5`）验收报告

- **批次编号**：`20270102-gem-99w5`（标签 `gem99w5`，工作分支 `batch/20270102-gem-99w5`）
- **完成时间**：`2027-01-02T01:40:00+09:00`
- **交付规模**：16/16 全新项目（累计 **1,584/1,584**，与历史 98 批次 1,568 项目零重叠）
- **配额核验**：探索研发项目 **4/4**（P11/P12/P13/P15，均 12 种子配对 t 检验 + 3 名独立评审）、真实需求证据项目 **5/4**（P05/P06/P07/P08/P10）、独立评审总数 **24 人次**、每项目 ≥ 3 个真实权威参照

## 16 项交付总览

| 槽位 | 项目 ID | 项目名称 | 类别 | 探索研发 | 真实需求 | 独立评审 | 官方结论 |
|---|---|---|---|---|---|---|---|
| P01 | `anguinea-newton-cubic-curve-studio--gem99w5--p01` | Anguinea (Serpentine) 牛顿蛇形三次曲线解析几何交互工作室 | A | 否 | 否 | 1 | — |
| P02 | `dumbell-sextic-curve-studio--gem99w5--p02` | Dumbbell Sextic 哑铃六次代数曲线几何与面积积分工作室 | A | 否 | 否 | 1 | — |
| P03 | `rassi-silai-4x4-path-region-puzzle-lab--gem99w5--p03` | Rassi Silai 4×4 区域唯一路径逻辑谜题与回溯验证实验室 | B | 否 | 否 | 1 | — |
| P04 | `mejilink-4x4-tile-loop-puzzle-lab--gem99w5--p04` | Mejilink 4×4 拼块周界单环逻辑谜题与唯一解验证实验室 | B | 否 | 否 | 1 | — |
| P05 | `pomerium-yaml-zero-trust-sec-auditor--gem99w5--p05` | Pomerium (config.yaml) 零信任身份代理离线安全审计器 | C | 否 | 是 | 1 | — |
| P06 | `esphome-yaml-iot-sec-auditor--gem99w5--p06` | ESPHome (YAML) 物联网固件配置离线安全审计器 | C | 否 | 是 | 1 | — |
| P07 | `kratos-yaml-ory-auth-sec-auditor--gem99w5--p07` | Ory Kratos (kratos.yml) 身份认证引擎离线安全审计器 | C | 否 | 是 | 1 | — |
| P08 | `biscuit-datalog-token-sec-debugger--gem99w5--p08` | Biscuit Datalog 离线授权令牌策略安全调试器 | C | 否 | 是 | 1 | — |
| P09 | `hartley-oscillator-chaos-lab--gem99w5--p09` | Hartley Oscillator 混沌振荡电路三维相空间与 Lyapunov 实验室 | A | 否 | 否 | 1 | — |
| P10 | `bunkerweb-env-waf-sec-auditor--gem99w5--p10` | BunkerWeb (.env) 开源 WAF 环境变量离线安全审计器 | C | 否 | 是 | 1 | — |
| P11 | `binary-insertion-vs-insertion-shell-quicksort-lab--gem99w5--p11` | Binary Insertion Sort vs Standard Insertion, Shell (Ciura) & Quicksort 12 种子对照实验 | D | 是 | 否 | 3 | 部分成立 |
| P12 | `binary-gcd-stein-vs-euclidean-lehmer-gcd-lab--gem99w5--p12` | Stein Binary GCD vs Euclidean Mod, Lehmer-Step & Even-Hybrid 12 种子对照实验 | D | 是 | 否 | 3 | 有条件成立 |
| P13 | `pairwise-vs-kahan-neumaier-naive-summation-lab--gem99w5--p13` | Pairwise vs Kahan, Neumaier & Naive 浮点求和精度 12 种子对照实验 | D | 是 | 否 | 3 | 有条件成立 |
| P14 | `murali-lakshmanan-chua-chaos-lab--gem99w5--p14` | Murali-Lakshmanan-Chua (MLC) 非自治驱动混沌电路相平面与 Poincaré 实验室 | A | 否 | 否 | 1 | — |
| P15 | `bounded-load-consistent-hash-vs-ring-hrw-jump-lab--gem99w5--p15` | Bounded-Load Consistent Hashing (c=1.25) vs Ring, HRW & Jump Hash 12 种子对照实验 | D | 是 | 否 | 3 | 有条件成立 |
| P16 | `persistent-segtree-range-kth-engine--gem99w5--p16` | Persistent Segment Tree (主席树) 静态区间第 k 小与版本快照引擎 | E | 否 | 否 | 1 | — |

## 4 项探索研发项目 V3 实证结论（12 种子配对 t 检验，df=11，t_crit=2.201）

1. **P11（Binary Insertion vs Insertion, Shell (Ciura) & Quicksort）— `部分成立`**
   - On random_uniform (n=400), Binary Insertion cuts comparisons by 92.8% vs Standard Insertion (2913 vs 40361), but shifts are identical (39968), so Shell (6434) and Quicksort (6729) dominate total ops; on nearly_sorted, Binary Insertion uses FEWER comparisons (2885 vs 5673).
   - 配对 t 检验（`nearly_sorted`）：Binary Insertion vs Insertion 比较数均值差 `-2788.17`（`t=-13.3363`，显著更少）。
2. **P12（Stein Binary GCD vs Euclidean Mod, Lehmer-Step & Even-Hybrid）— `有条件成立`**
   - Stein Binary GCD eliminates 100% of modulo divisions (0.0 vs 37.6 on random_64bit), but needs 44.2 vs 37.6 loop steps on random_64bit; on fibonacci_worst, EvenHybrid (17.9) and LehmerStep (34.2) both cut modulo ops sharply vs EuclidMod (71.6); on power2_heavy, SteinBinary (0.0) and LehmerStep (2.7) use the fewest modulo ops, while EvenHybrid (8.0) also beats EuclidMod (12.5).
3. **P13（Pairwise vs Kahan, Neumaier & Naive Floating-Point Summation）— `有条件成立`**
   - On uniform_positive, Pairwise beats Naive by 6.2 orders of magnitude (log10 err -17.45 vs -11.24); on large_spike_tiny_tail (±1e16 spike), BOTH Pairwise (err=4.1) and Kahan (err=0.6) lose significant digits, whereas Neumaier stays near machine precision (mean abs err=8.72e-13).
4. **P15（Bounded-Load Consistent Hashing vs Ring, HRW & Jump Hash）— `有条件成立`**
   - Under Zipf(alpha=1.2) hot-key skew, Bounded-Load strictly caps peak/mean load at 1.250x vs ClassicRing 6.016x, HRW 6.145x, and JumpHash 5.873x (all p<0.05); on uniform_keys 10% node removal, Bounded-Load churn is 10.16% vs ClassicRing 10.01% (p<0.05), HRW 10.06% (n.s., t=0.3934), and JumpHash 9.91%.

## V3 独立评审修复摘要与环境限制诚实声明

- **安全与逻辑修复**：P03 补齐内置解边列表并在 `verify()` 中校验提示格；P05/P06/P07/P10 均完成转义引号注释剥离、严格占位符正则、IPv6 `[::]`、`expandtabs(2)`、行内 YAML 数组、`smtp://` 与 `API_WHITELIST_IP` 加固；P08 新增非对象 JSON 防护、`stripDatalogComments()`、`1 == 1` 恒真式与严格 `sealed !== true` 检查；P11/P12/P13/P15 完成统计结论修正、负数/空节点边界防护及图表标注增强，全部测试与视觉核查 100% 通过。
- **环境限制诚实记录**：沙箱内无 Headless Chromium（所有前端 HTML/JS 逻辑通过 Node VM 语法校验与独立 Python 数学/组合验证器复验，4 张 Matplotlib 基准图均经视觉核查）；沙箱无 GitHub PAT/SSH 写凭据，所有提交、合并与账本已在本地 `main` 与 `lab/coordination` 完成并通过 Git Bundle 归档交付。
