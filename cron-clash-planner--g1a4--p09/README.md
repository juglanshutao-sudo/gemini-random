# P09 · Cron Clash Planner (`cron-clash-planner--g1a4--p09`)

> 批次 `20261230-g1a4` · 类别：**C 实用独立软件** · 标签：**真实需求** · 当前阶段：**V1**

## 1. 真实需求证据
- [`multica#13286`](https://github.com/multica-ai/multica/issues/13286) (2026-12-21) 与 [`node-cron#624`](https://github.com/node-cron/node-cron/issues/624) (2026-10-24)：夏令时（DST）跳变导致定时任务静默漏跑或重复触发。
- [GitHub Community #156282](https://github.com/orgs/community/discussions/156282)：整点 `:00` 触发的 GitHub Actions 定时任务普遍延迟 20–45 分钟。

## 2. 优秀参照
- [cronscope](https://github.com/RootX22/cronscope)、[cronv](https://github.com/takumakanari/cronv)、[cronviz](https://github.com/federatedmedia/cronviz)。补齐任务执行**耗时重叠建模**、真实 IANA 时区 DST 跳过/重复检测与最小偏移排期优化。

## 3. 运行与验证
```bash
python3 src/cron_clash.py samples/jobs.json --date 2026-03-08 --tz America/New_York
python3 -m unittest tests/test_cron_clash.py -v
```
