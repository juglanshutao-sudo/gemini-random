# 加权会合哈希 (Weighted HRW) 一致性路由引擎

- **批次 / 槽位**：`20270101-g42c` / `P15`
- **类别**：`G`（探索研发：`False`，真实需求：`False`）
- **入口**：`src/hrw_router.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

基于 BLAKE2b 哈希与指数顺序统计量 (-weight / ln(u)) 的加权 Rendezvous (HRW) 一致性哈希路由器，支持无虚拟节点环的 O(N) 精确权重比例分配与节点扩缩容最小键迁移。

## 核心机制与 V2 实测结果

V1 修复了源码字面空字节缺陷；V2 修复了 R5 发现的 P0 浮点边界缺陷——将 64 位除法升级为 53 位严格开区间均匀映射 u=(val53+0.5)/2^53 ∈ (0,1)，数学上彻底杜绝 u=1.0 触发 ZeroDivisionError。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- 无（非真实需求安全审计配额项）
