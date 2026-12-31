# Levenshtein / Hirschberg 线性空间 / Ukkonen 带状序列比对引擎

- **批次与槽位**：`20261231-g34x` / `P14`
- **分类**：`E`（交互/系统引擎）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/aligner.py`

## 项目概述
纯 Python 实现的三算法序列比对与编辑距离引擎：完整动态规划、O(min(M,N)) 空间 Hirschberg 分治回溯与 O(k·N) Ukkonen 阈值带状编辑距离，带 CLI 与严格一致性校验。

## 核心机制与 V2 整改亮点
V2 修复自定义 gap 符号与输入序列字符冲突及 max_k < 0 边界异常，并新增命令行比对接口。

> **实测结论**：Hirschberg 线性空间比对与全表 DP 编辑距离 100% 一致，Ukkonen 带状阈值精准截断。

## 参考项目与差距分析
- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/rapidfuzz/python-Levenshtein
- https://github.com/scipy/scipy

**差距分析**：RapidFuzz 与 python-Levenshtein 侧重 C++ 扩展高速测距，不直接暴露 Hirschberg 线性空间回溯与 Ukkonen 带状阈值算法的透明对照实现。本项目适合教学、算法验证与无编译依赖比对。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
