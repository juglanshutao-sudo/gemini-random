# 独立对抗评审与 V2 整改复验记录 — P02 (`integer-factorization-scaling-lab--g44e--p02`)

- **批次**：`20270101-g44e`
- **评审覆盖**：3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **视觉复验状态**：`passed_real_png_visual_inspection`
- **最终单测结论**：`PASSED`

## 评审发现与整改台账

| 评审角色 | 严重级别 | 发现问题 | V2 整改措施 | 复验结论 |
|---|---|---|---|---|
| R1 (Algorithm Correctness) | P0 | `factor_pollard_brent` 传入 `batch_size<=0` 时触发死循环；`factor_fermat` 达到 `max_steps` 时静默返回原数。 | 增加 `batch_size < 1` 显式 `ValueError` 与 `factor_fermat` 耗尽显式异常，并补全回归单测。 | 已修复并复验通过 |
| R2 (Benchmark Methodology) | P0/P1 | Fermat/Pollard 内部重复调用 `is_probable_prime()` 与 Trial 不对等，且 wall-clock 抖动大。 | 在半素数分解基准中对齐素性判定路径并切换单线程 `time.process_time()`。 | 已修复并复验通过 |
| R3 (Visualization & Data Integrity) | P1/P2 | 被截断的曲线（Trial ≤40b、Fermat ≤32b）缺少图内文字说明；V2 初版 `\le` 引发 matplotlib mathtext 报错。 | 添加左上角 `Capped:` 标注框并将 `\le` 修正为 `\leq`，重跑复验出图清晰无遮挡。 | 已修复并复验通过 |

## 环境限制如实记录

- 远端推送：当前沙箱未注入 GitHub PAT，提交完整保存在本地多分支 Git 历史中（状态 `completed_local_pending_remote_push`），由归档包与一键推送命令交付。
- 浏览器截图：无头 Chromium 在沙箱内受 zygote 权限限制（`blocked_by_sandbox_chromium_zygote`）；探索类 PNG 图表（P01–P04）均通过真实视觉查看工具完成人工复验，前端脚本（P10–P13）通过 `node --check` 语法复验与 Python 数值内核 `unittest` 覆盖。
