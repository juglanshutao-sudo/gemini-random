# Gomory-Hu 全点对最小割树引擎 (Gusfield 算法)

- **批次 / 槽位**: `20270101-g43d` / `P16`
- **类别**: `G` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `src/core.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
基于 Gusfield（1990）简化算法，仅通过 n-1 次无向图 Edmonds-Karp 最大流构建全点对最小割树，支持 O(n) 树路径瓶颈查询与最小割 (S, T) 顶点划分提取。

## 核心机制与 V2 关键结论
V2 补齐 max_flow_min_cut 与 min_cut 的顶点边界及 bool 类型拦截、移除 1<<60 哨兵、新增 cut_partition(u, v) 割集划分接口并在单测中直接核验割集跨边容量之和精确等于最小割值。

## 参照项目与差距分析
- https://github.com/networkx/networkx
- https://github.com/igraph/igraph
- https://github.com/google/or-tools

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **整改摘要**: R5 指出负顶点索引触发 IndexError、min_cut 接受 bool 及缺少割集划分验证。V2 全部修复并新增 cut_partition 与全点对一致性测试。
- **视觉检查**: `not_applicable_library_engine`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
