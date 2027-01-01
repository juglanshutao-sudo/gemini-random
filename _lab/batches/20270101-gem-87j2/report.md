# Gemini Random 第 87 批 (`20270101-gem-87j2`) 验收报告

- **批次号**: `20270101-gem-87j2`（标签 `gem87j2`，开发分支 `batch/20270101-gem-87j2`）
- **完成时间**: `2027-01-01T13:22:00+09:00`
- **本批规模**: `16/16` 全新零重叠项目（4 个探索研发、5 个真实需求证据、24 次独立子智能体评审，历史累计达到 **1,392/1,392** 项目 / 87 批次）
- **独立评审概况**: 3 名独立只读子智能体执行 24 次评审；V2 检出 1 个 `Fail`（P07 PrivateBin INI 行内注释绕过）与 10 个 `Warn`，全部 11 项均已在 V3 完成代码修复、回归复测与图表视觉复验。

## 16 个项目总表

| 槽位 | 项目 ID | 分类 | 类型标注 | 独立评审 | 官方结论 | V3 验证结果 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| P01 | `pedal-curve-ellipse-geometry-studio--gem87j2--p01` | A | 普通项目 | 1 | — | 垂足正交残差 4.44e-16–1.33e-15；Steiner 面积公式与 N=720 数值积分相对误差 4.43e-5–9.02e-5。 |
| P02 | `guilloche-epitrochoid-rosette-studio--gem87j2--p02` | A | 普通项目 | 1 | — | 解析导数 vs 中心差分误差 1.74e-10–1.64e-9；格林公式 N=2400 积分 vs 解析面积相对误差 9.47e-16–6.45e-15。 |
| P03 | `bosnian-road-4x4-snake-puzzle-lab--gem87j2--p03` | B | 普通项目 | 1 | — | verify_bosnian_road.py 实测 BR-1 SOLUTIONS=1 (12格闭环), BR-2 SOLUTIONS=1 (12格闭环)。 |
| P04 | `detour-4x4-region-turn-puzzle-lab--gem87j2--p04` | B | 普通项目 | 1 | — | verify_detour.py 实测 len(ALL_CYCLES)==6，DT-1 SOLUTIONS=1，DT-2 SOLUTIONS=1。 |
| P05 | `taiga-env-agile-sec-auditor--gem87j2--p05` | C | 真实需求 | 1 | — | python3 audit_taiga.py --self-test -> TAIGA SELF-TEST PASS: insecure=7, hardened=0。 |
| P06 | `openproject-env-pm-sec-auditor--gem87j2--p06` | C | 真实需求 | 1 | — | python3 audit_openproject.py --self-test -> OPENPROJECT SELF-TEST PASS: insecure=7, hardened=0。 |
| P07 | `privatebin-ini-paste-sec-auditor--gem87j2--p07` | C | 真实需求 | 1 | — | python3 audit_privatebin.py --self-test -> PRIVATEBIN SELF-TEST PASS: insecure=7, hardened=0（含行内注释回归用例）。 |
| P08 | `sd-jwt-rfc9901-selective-disclosure-debugger--gem87j2--p08` | C | 真实需求 | 1 | — | Node VM 静态与语法验证通过；严格 Base64URL 盐值与 _sd_alg/KB-JWT 校验逻辑就位。 |
| P09 | `rossler-hyperchaos-4d-lab--gem87j2--p09` | A | 普通项目 | 1 | — | verify_rossler_4d.py (dt=0.002) 实测 d=0.045: λ=[+0.0596, +0.0548, +0.0211, -13.5868]；d=0.050: λ=[+0.1386, +0.0245, +0.0051, -22.4901]；d=0.055: λ=[+0.1558, +0.0347, +0.0132, -49.0394]。 |
| P10 | `wakapi-yml-codingstats-sec-auditor--gem87j2--p10` | C | 真实需求 | 1 | — | python3 audit_wakapi.py --self-test -> WAKAPI SELF-TEST PASS: insecure=7, hardened=0。 |
| P11 | `aberth-ehrlich-vs-durand-kerner-newton-polyroot-lab--gem87j2--p11` | D | 探索研发 | 3 | 部分成立 | 12 种子复现通过；verdict=部分成立（H1_t=10.54 成立，H2_t=-46.47 否证，H3a_t=36.74 / H3b_t=15.18 成立）。 |
| P12 | `importance-sampling-vs-mc-stratified-antithetic-rare-event-lab--gem87j2--p12` | D | 探索研发 | 3 | 有条件成立 | 12 种子复现通过；verdict=有条件成立（H1_t=138.41，H2_t=4.46，H3 对抗重尾 ESS=0.39% / t=13.55 确认失效边界）。 |
| P13 | `3opt-vs-2opt-oropt-nearest-neighbor-tsp-lab--gem87j2--p13` | D | 探索研发 | 3 | 部分成立 | 12 种子复现通过；verdict=部分成立（H1_t=1.89 否证，H2_grid_t=1.47 否证，H3 耗时比 18.97× / t=11.30 成立）。 |
| P14 | `kicked-rotor-chirikov-standard-map-lab--gem87j2--p14` | A | 普通项目 | 1 | — | verify_standard_map.py 实测 K=0.5000(λ₁=+0.00043), K=0.9716(λ₁=+0.00035), K=2.5000(λ₁=+0.52017), K=5.0000(λ₁=+0.97043), max|det(J)-1|<=4.44e-16。 |
| P15 | `tans-fse-vs-huffman-rle-raw-entropy-lab--gem87j2--p15` | D | 探索研发 | 3 | 有条件成立 | 12 种子无损往返全通过；verdict=有条件成立（H1_t=57.76 成立，H2 RLE 胜出 t=89.84，H3 帧开销 t=39.44）。 |
| P16 | `order-statistic-treap-rank-engine--gem87j2--p16` | E | 普通项目 | 1 | — | python3 ost_treap.py --self-test -> OST-TREAP SELF-TEST PASS: fuzz=5000 steps, final_len=1311, bench_4k_ins_1k_kth_ms=19.04。 |

## 4 个探索研发项目核心实验结论（12 种子，配对 $t$ 检验 $df=11, t_{\text{crit}}=2.201$）

1. **P11（多项式求根：Aberth-Ehrlich vs Durand-Kerner / Newton 降阶 / 伴随矩阵 QR）— 官方结论：`部分成立`**
   - 良态 12 次多项式 AE（13.33 迭代）显著快于 DK（27.75 迭代，$t=10.54$）；聚簇近重根 AE（19.83）亦显著少于 DK（34.83，$t=36.74$）。
   - 但在病态 14 次类 Wilkinson 多项式上，受限 200 次迭代时 AE Hausdorff 误差（`6.92e-7`）反而大于 Newton 降阶（`2.23e-7`，$t=-46.47$），H2 被严格否证；且 LAPACK 伴随矩阵 QR（`0.105 ms`）仍显著快于纯 Python AE（`1.018 ms`，$t=15.18$）。
2. **P12（稀有事件估计：指数倾斜重要性采样 vs 粗 MC / 对偶 / 分层采样）— 官方结论：`有条件成立`**
   - 极端稀有高斯和（$d=8, p=1.105\times 10^{-5}$）中 IS 将相对 RMSE 由粗 MC 的 `100.0%` 压低至 `3.65%`（降低 `27.4×`，$t=138.41$）；中等尾部（$Z>2.5$）亦显著优于粗 MC（$t=4.46$）。
   - 对抗性重尾 Student-$t_3$（$T>5$）中误用轻尾高斯提议导致有效样本比 ESS 崩塌至 `0.39%`，IS 相对 RMSE 恶化至 `20.32%`，显著劣于分层采样 `0.70%`（$t=13.55$）。
3. **P13（TSP 局部搜索：3-Opt vs 2-Opt / Or-Opt / 最近邻）— 官方结论：`部分成立`**
   - 修复 Or-Opt 环绕切片后，均匀 $N=36$ 工况下 Or-Opt 改善率达 `16.61%`（几乎追平 3-Opt 的 `16.71%`），2-Opt 为 `14.68%`。
   - 3-Opt 相对 2-Opt 的路径缩短未达 $p<0.05$ 显著性（均匀 $t=1.89$，网格 $t=1.47$），H1 与 H2 均未通过；而 3-Opt 耗时达 2-Opt 的 `18.97×`（`6.00 ms` vs `0.316 ms`，$t=11.30$）。
4. **P15（熵编码：tANS / FSE vs 规范霍夫曼 / RLE / 原始定长）— 官方结论：`有条件成立`**
   - 偏态非二进 i.i.d. 流（$p_0=0.72, H=1.4448$）中 tANS 以 `1.4633 b/sym` 显著突破霍夫曼 `1.6026 b/sym` 整数码长下限（$t=57.76$），全量无损往返校验通过。
   - 强相关马尔可夫突发流（$p_{\text{stay}}=0.90$）中 RLE（`1.1002 b/sym`）大幅击败零阶无记忆 tANS（`3.0045 b/sym`，$t=89.84$）；均匀不可压缩流中 tANS 帧开销（`3.0172`）高于霍夫曼（`3.0078`，$t=39.44$）。

## 环境限制与诚实说明

- 沙盒无 Headless Chromium 浏览器，交互 HTML 页面通过脚本静态解析、Node VM 执行与独立 Python 数学/穷举核验脚本双重验证；4 张探索基准图表均通过视觉工具逐张核验确认零重叠。
- 沙盒未配置 GitHub 写入凭据（PAT/SSH Key），无法直接执行 `git push` 推送至 `juglanshutao-sudo/gemini-random` 远端，已完成本地 `main` 合并、全量目录重建、`0 errors` 合规校验与本地源码包/Git bundle 归档交付。
