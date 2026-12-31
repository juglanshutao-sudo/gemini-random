# 4D 磁通控制平滑忆阻蔡氏电路 (Smooth Cubic Memristive Chua) 混沌实验室

- **项目编号**: `memristor-chua-hyperchaos-lab--gem79b4--p14`
- **所属批次**: `20270101-gem-79b4` (`P14`, 类别 `D`)
- **探索研发**: 否 | **真实需求证据**: 否 | **独立评审数**: 1

## 项目简介
基于 Bao-Liu-Xu (2010) 平滑三次磁通控制忆导 W(w)=a+3bw² 的四维忆阻蔡氏电路交互混沌实验室与 Python RK4/Benettin 验证器，实测三组参数均展现有界双涡卷混沌吸引子（λ₁∈[+0.217, +0.356], maxR∈[10.36, 12.41], w∈[−3.01, +3.07]）。

## 验证与运行方式
- 入口文件: `index.html / verify_memristor_chua.py`
- 验证命令: `python3 verify_memristor_chua.py & Node.js VM 校验`

## V2 独立评审与 V3 修复复验
Reviewer-A 审阅结论 NEEDS_FIX（指出前后端 ODE 不一致及衰减/未越界问题）→ V3 已将前端与 Python 验证器彻底统一为 Bao-Liu-Xu 平滑三次主动忆阻蔡氏电路，数值复验 λ₁=+0.29087、有界且充分穿越非线性区。

## 权威参照
- [Bao, Liu & Xu (2010) — Transient chaos in smooth memristor oscillator (Chinese Physics B)](https://iopscience.iop.org/article/10.1088/1674-1056/19/3/030510)
- [Itoh & Chua (2008) — Memristor Oscillators (Int. J. Bifurcation and Chaos)](https://www.worldscientific.com/doi/abs/10.1142/S0218127408022354)
- [Strukov et al. (2008) — The missing memristor found (Nature)](https://www.nature.com/articles/nature06932)
