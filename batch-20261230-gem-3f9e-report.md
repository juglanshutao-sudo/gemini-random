# Gemini Random 自主研发实验室 — Batch 7 (`20261230-gem-3f9e`) 验收报告

- **批次编号**：`20261230-gem-3f9e`（标签 `gem3f9e`，工作分支 `batch/20261230-gem-3f9e`）
- **完成进度**：`16 / 16`（累计 `112 / 112` 个零重叠独立作品，覆盖 Batches 1–7）
- **硬性配额达标**：探索研发 `4 / 4`（P11/P12/P13/P15，各 3 名独立评审）、真实需求证据 `5 / 4`（P05/P06/P07/P08/P10，含全部 C 类工具）、每项目真实参照 `≥ 3` 条、独立评审总数 `24` 人次（累计 `168` 人次）
- **自动化回归与校验**：HTML `node --check` `7/7 PASS`，Python 单元测试与数值验证 `10/10 PASS`，4 张探索实验图表均已完成 V3 视觉复查，`_lab/scripts/validate_repo.py` 合规校验 `0` 错误。

## 探索研发项目官方结论汇总（4 项 · 各 3 名独立评审）

| 槽位 | 项目 | 实验规模 | 核心量化结果 | 官方结论 |
| :--- | :--- | :--- | :--- | :--- |
| **P11** | `conformal-prediction-shift-lab--gem3f9e--p11` | 12 种子，目标覆盖率 90% | i.i.d. `Split_CP` 覆盖率 `90.88%`（宽度 `2.366`），`Gaussian` 过覆盖 `92.78%`（宽 `+12.31%`，未达 `<0.86` 或 `≥15%` 严苛阈值）；偏移下 `Split_CP` 降至 `80.92%`，`Weighted_CP` 恢复至 `91.25%`（宽 `1.852×`，无穷区间率 `0.017%`） | **部分成立** |
| **P12** | `retry-backoff-thundering-herd--gem3f9e--p12` | 12 种子，500 客户端，cap=40，max_ticks=1200 | 消除截断后全部策略 100% 完成；`Full_Jitter` 峰值降 `81.70%`（`91.5` vs `500`）、`t95` 提速 `95.23%`（vs `NoJitter` `638.0`）与 `45.66%`（vs `Fixed` `56.0`）、总尝试降 `49.35%`；`Decorrelated_Jitter` 综合最优（峰值 `70.08`、尝试 `1860.2`、`t95=29.01`） | **成立** |
| **P13** | `feature-selection-collinear-lab--gem3f9e--p13` | 12 种子，`n=150, p=60, k=8` | 同号块高 SNR 下先知 top-8 `ElasticNet - Lasso = 0.0`（未达 `+0.15`）；去除先知截断后 `ρ=0.85` 原始支持集 Jaccard：`Lasso 0.937`（MSE `4.596`）反超 `ElasticNet 0.668`（MSE `5.326`），仅 `OMP` 崩塌至 `0.416` | **已否证** |
| **P15** | `bloom-join-vs-hash-join-lab--gem3f9e--p15` | 10 种子，8 节点解析网络成本模型 | `s=0.02` 时 `Bloom_FPR02`（`2.054 MiB`）较 `Shuffle_HJ`（`22.43 MiB`）降流量 `90.84%`；`s=0.35` 时反超 `Broadcast_HJ`（`8.947` vs `8.545 MiB`，`1.047×`）；`FPR=0.20` 较 `FPR=0.01` 膨胀 `3.07×`（不含 CPU/哈希/数据倾斜开销） | **有条件成立** |

## V2 独立评审 → V3 关键修复记录
- **P02**：修复 `Phase Sweep` 关闭时仍空转 60fps `shadowBlur` 重绘问题，补齐控件事件监听与 `2π` 滑块上限。
- **P05**：将 `ingress` 正则抽取升级为字符串感知的平衡花括号扫描器（修复字符串含 `}` 漏报），并支持 HCL `jsonencode` 数组通配符 `Action = ["*"]`。
- **P06**：补齐 `systemd` 反斜杠续行拼接与 `ExecStart=` 清空重置语义，豁免 `Type=oneshot` 的 `SYS006` 误报，扩展 `chmod 0777` 检查至 `ExecStartPre/Post`。
- **P07**：支持 `.PHONY +=` 与续行，捕获带引号及拆分参数的 `rm -r -f "$(VAR)/"`，将 `MK004` 收窄为仅对重复 recipe 告警（允许合法前置依赖合并）。
- **P08**：为 `innerHTML` 输出补齐 `escapeHtml()` 转义消除 DOM XSS，严格校验主机数与无前导零 IPv4 八位组。
- **P09**：将 MST 洞穴代表点由 BFS 中点改为真实几何质心吸附点，并将起终点固定在最大连通分量内。
- **P10**：修复 CRITICAL 级占位符漏报（新增 ICU MessageFormat 与扩展 `printf` 解析），递归展平 JSON 数组并改用 `Counter` 校验占位符重数。
- **P11/P12/P13/P14/P15**：修复 P11 误差棒文字重叠并输出 `inf_interval_rate`；P12 扩容 `max_ticks=1200` 消除 `Exp_NoJitter` 60% 右截断偏差；P13 提升坐标下降迭代至 `500` 步并新增非先知原始支持集 Jaccard；P14 前端新增 `1e-3` Nyquist 噪声开关；P15 统一 `MiB` 单位并补充 10 种子标准差与解析模型标注。

## 环境限制诚实说明
- 沙箱 VM 处于离线状态（禁止外网 `git push`），且浏览器网页端向 GitHub 上传文件受平台安全策略拦截，远端 `juglanshutao-sudo/gemini-random` 的 `main` 仍停留在此前同步节点；本次已生成完整本地 Git Bundle 与源码包，可在本地一条命令推送同步全部 112 个项目。
- 沙箱无 Headless Chromium，HTML 应用已通过 `node --check` 与代码审计验证，未伪造浏览器截图。
