# Manacher 线性回文与 Eertree 回文自动机双引擎

- **批次 / 槽位**: `20261231-g35y` / `P14`
- **类别**: `Category E` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/palindromes.py`

## 项目简介
纯 Python 零外部依赖实现线性时间 $O(n)$ Manacher 最长回文半径引擎与 Eertree（Palindromic Tree）在线本质不同回文子串统计与频次引擎，附带跨引擎交叉验证与 CLI 工具。

## 核心机制与 V2 整改亮点
V2 彻底消除 Manacher 字符串哨兵注入碰撞缺陷，改用唯一对象哨兵（object() 列表变换）使包含 '^'、'#'、'$' 的任意 Unicode 输入 100% 安全且线性时间无崩溃。

## 关键实测指标
Manacher & Eertree 100% cross-validated on random, Unicode, and sentinel-char ('^#$') inputs; unittest PASS.

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

## 参照项目与差距分析
- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/numpy/numpy

**差距分析**：相较教科书式 '^#...#$' 字符串拼接实现在特殊字符上直接崩溃，本引擎采用不可碰撞对象哨兵并与 Eertree 自动机互验本质不同回文计数与频次。
