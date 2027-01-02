# Gemini Random 自主研发实验室 · 第 111 批（`20270102-gem-111i8`）验收报告

- **批次号**: `20270102-gem-111i8`（Tag: `gem111i8`，工作分支: `batch/20270102-gem-111i8`）
- **完成时间**: `2027-01-02T11:50:00+09:00`
- **配额核验**: 16/16 项目完成｜探索研发 **4/4**（≥4）｜真实需求证据 **5/5**（≥4）｜权威参照 **48 条**（每项目 ≥3）｜独立子智能体评审 **24 人次**（普通项目 1 名、探索项目 3 名）
- **累计进度**: 第 1–111 批累计 **1,776 / 1,776** 项目完成（444 探索研发、556 真实需求证据、2,664 独立评审人次）
- **诚实环境记录**: 本批次 24 人次独立评审均由 3 个并行独立只读子智能体真实完成；4 张探索基准图均已完成真实视觉检查无重叠裁切；沙箱缺少 Headless Chromium（前端以 Node VM 严格逻辑/安全函数复验替代浏览器截图），且尚未配置 GitHub 写入凭据（已完整保留本地提交与 Git Bundle 供离线同步）。

## 探索研发项目官方结论汇总（12 种子, df=11, t_crit=2.201）

| 槽位 | 项目 | 官方结论 | 核心量化结果与边界 |
| :--- | :--- | :--- | :--- |
| P11 | Rendezvous (HRW) vs Maglev / Ring-64 / Modulo | **成立** | 稳态 CV=0.06939 显著优于 Ring-64 (0.13003, `t=-6.64`)；单节点移除重映射 0.0496 较取模 (0.9513) 低 19.18× (`t=-603.58`) 且优于 Maglev (0.0744, `t=-13.22`)；20% 震荡 0.2013 优于 Maglev (0.2244, `t=-8.98`) |
| P12 | Boldi-Vigna Zeta (k=3) vs Elias Gamma/Delta/Varint | **已否证** | Zipf(α=1.4) 上 Zeta 6.0769 bpi 显著劣于 Elias Delta 5.9933 bpi (`t=+11.56`)；Geo(p=0.45) 3.5966 劣于 Gamma 2.4594 与 Delta 2.8594；Uniform 37.1461 劣于 Varint 31.9440 与 Delta 35.0052，触发预注册失败判据 |
| P13 | Wegener 自底向上堆排序 vs Floyd 标准堆/归并/希尔 | **有条件成立** | N=2,000 下随机/近乎有序/逆序比较数分别降 39.96%/41.83%/35.11% (`t=-1004.75/-2829.67/-1559.34`) 且 O(1) 原地；但总比较数仍高于 O(N) 辅助空间归并排序 (22,636.6 vs 19,442.1, `t=+314.20`) |
| P15 | Tunstall (8-bit VF) vs Huffman / RLE / 定长码 | **成立** | p=0.95 极偏二元流 0.3273 bps 突破单符号 Huffman 1.000 bps (`t=-302.08`) 并胜 RLE 0.8645 (`t=-66.46`)；p=0.70 达 0.8922 bps；4 符号偏斜流 1.3932 bps 优于 Huffman 1.4483 (`t=-19.77`) |

## 全 16 项目清册与 V3 复验状态

| 槽位 | 项目 ID | 类别 | 需求/探索 | 评审 | 关键 V3 修复与复验 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| P01 | `hugelschaffer-egg-curve-studio--gem111i8--p01` | A | 常规研发 | 1 | 按评审意见重构自适应画布缩放逻辑 sc = Math.min(halfW/(maxX*1.2), halfH/(maxY*1.25))，覆盖全参数范围无裁切。 |
| P02 | `lune-hippocrates-quadrature-studio--gem111i8--p02` | A | 常规研发 | 1 | 按评审意见引入基于包络边界的自适应缩放系数 sc，确保所有合法直角三角形与月牙完整居中显示。 |
| P03 | `satogaeri-4x4-circle-slide-puzzle-lab--gem111i8--p03` | B | 常规研发 | 1 | 补充 paths.length === 0 守卫并复跑 verify_satogaeri.py，SG-1/SG-2 均返回 SOLUTIONS=1 PASS。 |
| P04 | `oh-hi-4x4-binary-balance-puzzle-lab--gem111i8--p04` | B | 常规研发 | 1 | 保持代码与验证脚本一致，复跑 verify_ohhi.py 全部通过（SOLUTIONS=1）。 |
| P05 | `snipeit-env-asset-sec-auditor--gem111i8--p05` | C | 真实需求 | 1 | 在 MAIL_HOST 判定中剥离 [] 方括号并复跑 --self-test（secure_score=100, insecure_findings=10, edge_findings=1, PASS）。 |
| P06 | `netdata-conf-monitor-sec-auditor--gem111i8--p06` | C | 真实需求 | 1 | 完整修复上述 3 处缺陷，新增边界实测验证 [::1]:19999 零误报、[web] ; comment 正确解析、[2001:db8::1]:19999 精确评为 MEDIUM，且 --self-test 全项 PASS（hardened_score=100, exposed_findings=8）。 |
| P07 | `nebula-yml-overlay-sec-auditor--gem111i8--p07` | C | 真实需求 | 1 | 在 NEB002 增加 :port 识别并在 NEB001 扩展 0-65535/1-65535 全端口区间检测，复跑 --self-test 全项 PASS（secure_score=100, insecure_findings=9）。 |
| P08 | `sarif-v210-security-report-debugger--gem111i8--p08` | C | 真实需求 | 1 | 完整应用上述两项安全强化并通过 Node VM 单元测试验证 src/%2e%2e/etc/passwd、<img src=x onerror=alert(1)>、vbscript:msgbox(1) 与 data:text/html 全部精准命中。 |
| P09 | `repressilator-elowitz-2000-oscillator-lab--gem111i8--p09` | A | 常规研发 | 1 | 保持代码与验证脚本一致，复跑 verify_repressilator.py 全项通过。 |
| P10 | `rathole-toml-tunnel-sec-auditor--gem111i8--p10` | C | 真实需求 | 1 | 补齐 heartbeat 非正数校验与 pkcs12_password 审计规则，复跑 --self-test 全部 PASS（secure_score=100, insecure_findings=7, tls_missing_root_flagged=true）。 |
| P11 | `rendezvous-hrw-vs-maglev-consistent-mod-hash-lab--gem111i8--p11` | D | 探索研发 (成立) | 3 | 在 build_maglev_table、assign_hrw、assign_modulo 入口添加严格空列表 ValueError 守卫，边界测试与 12 种子重跑全项通过（结论维持「成立」）。 |
| P12 | `zeta-code-vs-elias-gamma-delta-varint-lab--gem111i8--p12` | D | 探索研发 (已否证) | 3 | 采纳 B/C 全部意见：增加 k>=1 校验、将官方结论按预注册失败判据诚实修正为「已否证」、更新图表标题 Verdict: Falsified 与纵轴单位 Bits / Integer (Lower is Better)，重跑 12 种子并视觉复检新图表通过。 |
| P13 | `bottom-up-heap-vs-floyd-standard-mergesort-lab--gem111i8--p13` | D | 探索研发 (有条件成立) | 3 | 保持代码与结果一致，复跑 12 种子确认结论维持「有条件成立」。 |
| P14 | `lorenz96-atmospheric-chaos-lab--gem111i8--p14` | A | 常规研发 | 1 | 保持代码与验证脚本一致，复跑 verify_lorenz96.py 全部通过。 |
| P15 | `tunstall-vs-huffman-rle-fixed-prefix-code-lab--gem111i8--p15` | D | 探索研发 (成立) | 3 | 添加 k<2 与空流 ValueError 守卫，以唯一对象哨兵 _LEAF = object() 替代 -1，通过负符号 [-1, 0, -1, -1, 0] 往返测试并重跑 12 种子（结论维持「成立」）。 |
| P16 | `dawg-minimal-acyclic-dfa-engine--gem111i8--p16` | E | 常规研发 | 1 | 复查源码导入并复跑 dawg.py --self-test，确认 1,458 词全量成员与压缩率（4.191×）断言通过。 |
