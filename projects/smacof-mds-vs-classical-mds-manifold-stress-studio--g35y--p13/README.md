# SMACOF 多维标度 vs 经典 MDS 流形应力可视化工作室

- **批次 / 槽位**: `20261231-g35y` / `P13`
- **类别**: `Category D` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `web/index.html`

## 项目简介
交互式对比 Classical Torgerson MDS 与迭代 Guttman 优控 SMACOF MDS 在测地流形与非欧距离矩阵上的 2D 嵌入质量、单调下降 Kruskal Stress-1 曲线及 Shepard 散点诊断图。

## 核心机制与 V2 整改亮点
V2 修复全零距离矩阵（D=0）导致 Kruskal Stress-1 除极小值产生 2.74e8 异常峰值的数值边界缺陷，并补充零矩阵与退化嵌入回归测试。

## 关键实测指标
SMACOF monotonic stress decrease & D=0 exact Stress-1=0.0 unittest PASS; web/app.js node --check PASS.

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m http.server 8000  # 然后访问 web/index.html
```

## 参照项目与差距分析
- https://github.com/JustGlowing/minisom/
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

**差距分析**：相较黑盒降维库调用，本项目在浏览器中逐迭代可视化 Guttman 变换如何单调压缩 Kruskal Stress-1 并实时对照经典双中心化特征分解结果。
