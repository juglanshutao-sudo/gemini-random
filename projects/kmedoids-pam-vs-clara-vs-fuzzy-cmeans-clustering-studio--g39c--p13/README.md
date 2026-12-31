# 中心点与模糊聚类对比工作室 (K-Medoids PAM vs CLARA vs Fuzzy C-Means)

- **批次与槽位**: `20261231-g39c` / `P13`
- **类别**: `D` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `web/index.html`

## 项目概述
交互式聚类算法对比工作室与 Python 核心引擎，直观对比 K-Medoids (PAM)、大样本抽样 CLARA 与模糊 C 均值（FCM）的簇中心、隶属度与目标代价。

## 核心实现与 V2 整改要点
V2 修复 R5 发现的 P0/P1 缺陷：前端 CLARA 由截取前 36 点改为 Fisher-Yates 5 轮随机抽样+全集代价择优（修复丢弃第 3 簇问题）、PAM 泛化任意 k、FCM 引入 log-sum-exp 数值稳定（m=1.0001 无 NaN 溢出）并严格校验 NaN/Inf 与 n_draws≥1。

## 参考项目
- https://github.com/JustGlowing/minisom/
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

## 真实需求证据
- N/A（非真实需求审计类项目）

## 评审与验证
- **评审覆盖**: 1 independent QA reviewer (R5 Functional/Code QA)
- **视觉验证**: `blocked_by_sandbox_chromium_zygote`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
