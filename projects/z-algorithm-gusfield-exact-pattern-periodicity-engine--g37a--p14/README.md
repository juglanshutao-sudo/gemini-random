# Gusfield Z 算法精确模式匹配与字符串周期/边界引擎

- **批次 / 槽位**: `20261231-g37a` / `P14`
- **类别**: `E`（探索研发：`False`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/z_engine.py`

## 项目简介
基于 Dan Gusfield 线性时间 Z-Box 算法实现 O(n+m) 精确多模式匹配、全量出现位置检索、最小周期判定与全部真前后缀边界（borders）分析引擎。

## 核心机制与 V2 整改亮点
采用显式 [l, r] Z-Box 维护线性扫描并复用 `None` 哨兵替代普通字符避免分隔符碰撞；V2 补充严格 `str` 类型检查与随机串对照朴素算法的压力验证。

## 参照项目与差距分析
- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/numpy/numpy
- https://github.com/grantjenks/python-sortedcontainers

**差距分析**：Python 内置 `str.find` 不暴露 Z 数组、最小周期与全部边界信息；本引擎在严格 O(n) 时间内一站式输出匹配位置与字符串结构特征。

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **评审摘要**：R5 指出缺少非 `str` 输入类型校验及分隔符哨兵安全隐患。V2 改用元组 `None` 哨兵并新增严格类型校验与随机回归单测通过。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
