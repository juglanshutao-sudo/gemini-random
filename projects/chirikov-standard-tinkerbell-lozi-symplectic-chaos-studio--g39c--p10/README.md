# 辛混沌相空间交互工作室 (Chirikov Standard / Tinkerbell / Lozi Map)

- **批次与槽位**: `20261231-g39c` / `P10`
- **类别**: `A` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `web/index.html`

## 项目概述
交互式 HTML5 Canvas 与 Python 数值双端辛/耗散混沌相空间探索工作室，实时演化 Chirikov 标准映射、Tinkerbell 吸引子与 Lozi 分段线性吸引子，并验证辛映射 Jacobian 行列式守恒。

## 核心实现与 V2 整改要点
V2 按 R5 评审为全部轨道与 Jacobian 函数补充 NaN/Inf 及 bool 参数校验、在 lozi_orbit 补齐 abs(yn) > 1e6 发散保护，并修复前端 Tinkerbell 滑块无响应与 Lozi 参数显示不一致问题。

## 参考项目
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

## 真实需求证据
- N/A（非真实需求审计类项目）

## 评审与验证
- **评审覆盖**: 1 independent QA reviewer (R5 Functional/Code QA)
- **视觉验证**: `blocked_by_sandbox_chromium_zygote`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
