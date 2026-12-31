# Morton Z-Order 位交织与二维空间局部性交互工作室

- **批次 / 槽位**: `20270101-g43d` / `P12`
- **类别**: `A` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `web/index.html` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
实现 16 位二维坐标到 32 位 Morton Z-Order 码的无分支位交织编解码器，并支持在交互式 Canvas 上拖拽任意二维范围查询框，实时对比 Morton 连续段数与行主序扫描连续段数。

## 核心机制与 V2 关键结论
V2 修复前端响应式画布缩放下的鼠标命中坐标偏移（按 cv.width/rect.width 缩放）并为 JS mortonEncode 补齐无符号 >>> 0 移位保护。

## 参照项目与差距分析
- https://github.com/Forceflow/libmorton
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/scipy/scipy

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **整改摘要**: R5 指出前端拖拽坐标未按画布缩放比校正且 JS 位运算在高位返回有符号负整数。V2 全部修复并通过 node --check 与单测复验。
- **视觉检查**: `blocked_by_sandbox_chromium_zygote`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
