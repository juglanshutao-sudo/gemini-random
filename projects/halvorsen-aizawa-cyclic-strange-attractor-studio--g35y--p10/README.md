# Halvorsen 与 Aizawa 循环对称奇异吸引子 3D 交互工作室

- **批次 / 槽位**: `20261231-g35y` / `P10`
- **类别**: `Category A` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `web/index.html`

## 项目简介
基于四阶 Runge-Kutta (RK4) 积分与双轨 Benettin 最大 Lyapunov 指数估算的 3D 奇异吸引子交互工作室，实时对比循环对称 Halvorsen 与环面扭曲 Aizawa 混沌流形并支持双视角投影与 PNG/SVG 导出。

## 核心机制与 V2 整改亮点
V2 修复 rk4_step 与 estimate_lyapunov 未知 system 静默回退缺陷，将 Halvorsen 前端参数滑块安全收紧至 a∈[1.25, 2.20] 防止发散爆炸。

## 关键实测指标
Python RK4 engine + Lyapunov estimator unittest PASS; web/app.js node --check PASS; Halvorsen a slider bounded to [1.25, 2.20].

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m http.server 8000  # 然后访问 web/index.html
```

## 参照项目与差距分析
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/hukenovs/chaospy
- https://github.com/scipy/scipy

**差距分析**：相较静态混沌绘图脚本，本项目融合零依赖 3D Canvas 实时旋转、双系统切换与 Python 端可复现 Lyapunov 指数/轨迹导出引擎。
