# Gosper 蛇形六边形分形织机 (Flowsnake L-System Studio)

- **批次 / 槽位**: `20261231-g35y` / `P12`
- **类别**: `Category A` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `web/index.html`

## 项目简介
基于 60° 六角格 L-System 的 Gosper Flowsnake 空间填充曲线生成与交互式可视化织机，支持 0–5 阶实时演化、Hausdorff 分形维数指标、渐进生长动画与高精 SVG 矢量导出。

## 核心机制与 V2 整改亮点
V2 修复 export_svg([]) 空点集除零/崩溃缺陷，并修正 order=0 单线段在 SVG 视口中的精确居中排版。

## 关键实测指标
Python L-System + SVG exporter unittest PASS (order 0..4 & empty guard); web/app.js node --check PASS.

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m http.server 8000  # 然后访问 web/index.html
```

## 参照项目与差距分析
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**：相较简单 Turtle 分形演示，本项目将 Gosper 7 倍自相似缩放、边界分形维数与无损居中 SVG 矢量导出结合于同一轻量化 Canvas 工作室。
