# 四柱汉诺塔 Frame-Stewart 最优 DP 交互工作室

- **批次 / 槽位**: `20270101-g43d` / `P11`
- **类别**: `B` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `web/index.html` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
实现四柱汉诺塔（Reve's Puzzle）Frame-Stewart 动态规划最优步数表（精确复现 OEIS A007664）、最优切分点 k* 递归步序生成器、状态模拟器与 Canvas 单步/自动演示界面。

## 核心机制与 V2 关键结论
V2 修复 generate_frame_stewart_moves 与 verify_moves 未校验柱编号排列合法性导致的非法自移动与越界异常（P0），移除 1<<60 硬编码哨兵并在前端步进时持续保留 k* 指标。

## 参照项目与差距分析
- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/TheAlgorithms/Python

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **整改摘要**: R5 复现 src==dst 产生非法自移动及 dst=9 触发 IndexError（P0）。V2 增加四柱排列严格校验与回归单测，全部通过。
- **视觉检查**: `blocked_by_sandbox_chromium_zygote`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
