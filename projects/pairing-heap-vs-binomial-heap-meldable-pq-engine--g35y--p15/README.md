# 配对堆 vs 二项堆可合并优先队列双引擎 (Meldable PQ)

- **批次 / 槽位**: `20261231-g35y` / `P15`
- **类别**: `Category G` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/meldable_heaps.py`

## 项目简介
实现带句柄 O(1)/O(log n) decrease_key、O(1)/O(log n) meld 合并与结构不变量校验器的 Pairing Heap 与 Binomial Heap 双可合并优先队列引擎，支持随机操作序列差分验证。

## 核心机制与 V2 整改亮点
V2 为 BinomialHeap 补全 verify_invariants() 与 decrease_key()（含父指针冒泡交换句柄同步），并强化 PairingHeap 的双向链表 prev 指针、环路检测与游离节点防护。

## 关键实测指标
PairingHeap & BinomialHeap full push/pop/meld/decrease_key + strict verify_invariants() unittest PASS.

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

## 参照项目与差距分析
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/scipy/scipy

**差距分析**：相较 Python 标准库 heapq 缺失 O(1) meld 与句柄 decrease_key，本项目对称实现两种经典可合并堆并内置严格指针/度序列不变量审计器。
