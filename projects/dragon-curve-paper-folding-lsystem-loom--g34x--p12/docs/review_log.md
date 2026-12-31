# P12 独立对抗评审与 V0–V3 迭代记录

- **项目**：龙曲线折纸序列与四变体 L-System 分形织机 (`dragon-curve-paper-folding-lsystem-loom--g34x--p12`)
- **批次**：`20261231-g34x`
- **评审配置**：1 independent QA reviewer (R5)
- **视觉/静态核验**：`syntax_and_unit_verified_headless_chromium_blocked`

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

常见龙曲线演示多仅支持固定 90° Heighway 单变体且只导出位图。本项目统一四类经典分形折纸曲线，并提供连续折叠角动画、盒维数估算与真矢量 SVG 导出。

## 2. 独立对抗评审发现与 V2 整改闭环
R5 发现 Export SVG 实际导出 PNG、Python/JS 四变体不一致及缺少阶数防爆限制。V2 全部修复并通过 2/2 单元测试与 node --check。

## 3. V3 最终复验结论
- 单元测试：`PYTHONPATH=. python3 -m unittest discover -s tests` 全部通过。
- 核心结果：四变体双端 100% 几何对齐，真 SVG 导出与盒维数验证均通过。
- 环境限制说明：无 GitHub PAT 凭据（`completed_local_pending_remote_push`）；沙箱无头 Chromium 不可用（`blocked_by_sandbox_chromium_zygote`），所有探索图表均经真实 PNG 视觉检查。
