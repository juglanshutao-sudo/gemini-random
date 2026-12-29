# P08 · CSV Drift Profiler (`csv-drift-profiler--g1a4--p08`)

> 批次 `20261230-g1a4` · 类别：**C/E 实用数据工具** · 标签：**真实需求** · 当前阶段：**V1**

## 1. 真实需求证据
- [`evidently#1962`](https://github.com/evidentlyai/evidently/issues/1962) (2026-10-20)：单个极端离群值导致默认等宽分箱 PSI/KL/JS 失效，掩盖 `N(0,1)`→`N(1,1)` 显著漂移。
- [`evidently#1887`](https://github.com/evidentlyai/evidently/issues/1887) (2026-06-15)：常驻 Web UI 带来未授权路径遍历攻击面，凸显零服务静态 HTML CLI 的安全优势。

## 2. 优秀参照
- [evidently](https://github.com/evidentlyai/evidently)、[ydata-profiling](https://github.com/ydataai/ydata-profiling)、[whylogs](https://github.com/whylabs/whylogs)。本工具采用**基线分位数分箱 + `(-inf, +inf)` 开放尾箱 PSI** 配合双样本 KS 检验与 JSD，免服务一键输出 CI 退出码与静态 HTML 审计报告。

## 3. 运行与验证
```bash
python3 src/csv_drift.py samples/baseline.csv samples/candidate.csv --pk id --html-out evidence/drift_report.html
python3 -m unittest tests/test_drift.py -v
```
