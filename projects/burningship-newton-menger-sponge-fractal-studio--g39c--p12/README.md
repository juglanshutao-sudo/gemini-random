# 多模态分形交互工作室 (Burning Ship / Cubic Newton Basin / Menger Sponge SVG)

- **批次与槽位**: `20261231-g39c` / `P12`
- **类别**: `A` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `web/index.html`

## 项目概述
集 Burning Ship 逃逸分形、三次牛顿收敛域（z³-1=0）与可导出 Menger 海绵矢量 SVG 生成器于一体的分形交互工作室与 Python 核心库。

## 核心实现与 V2 整改要点
V2 修复 R5 发现的两项 P0 崩溃：禁止 menger_sponge_svg 接收浮点/布尔 depth 引发 RecursionError（并校验有限正 size）、将 newton_cubic_basin 迭代改写为 (2z+1/z²)/3 并加入 |z|>1e100 防溢出保护，消除 1e200 输入 OverflowError。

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
