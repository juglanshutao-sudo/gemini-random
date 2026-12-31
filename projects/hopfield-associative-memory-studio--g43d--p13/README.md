# Hopfield 联想记忆网络工作室 (Hebbian vs Storkey 学习规则)

- **批次 / 槽位**: `20270101-g43d` / `P13`
- **类别**: `D` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `web/index.html` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
实现支持经典 Hebbian 与高容量 Storkey 局部场学习规则的 Hopfield 联想记忆网络，验证异步更新下的 Lyapunov 能量单调下降性质，并提供 7×7 像素加噪与联想恢复交互画板。

## 核心机制与 V2 关键结论
V2 修复 energy() 与 recall() 缺失状态向量长度校验导致的 IndexError 或静默截断（P0），补齐 max_sweeps 校验、权重矩阵零对角/对称性单测及前端点击坐标按 rect 缩放。

## 参照项目与差距分析
- https://github.com/JustGlowing/minisom/
- https://github.com/scikit-learn/scikit-learn
- https://github.com/numpy/numpy

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **整改摘要**: R5 复现错误长度 state 导致 IndexError/静默忽略尾部元素（P0）及前端点击坐标缩放偏差。V2 全部修复并补齐对称性单测。
- **视觉检查**: `blocked_by_sandbox_chromium_zygote`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
