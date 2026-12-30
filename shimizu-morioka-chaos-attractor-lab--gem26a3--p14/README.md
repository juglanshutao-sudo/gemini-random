# Shimizu-Morioka 混沌吸引子与对称双翼分岔实验室

- **项目 ID**：`shimizu-morioka-chaos-attractor-lab--gem26a3--p14`
- **所属批次**：`20261230-gem-26a3`（槽位 `P14`）
- **类别**：`F` — 非线性混沌动力系统数值实验
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`index.html`

## 简介

交互式 3D 模拟 Shimizu & Morioka (1980) 对称混沌系统（dx=y, dy=x-λy-xz, dz=-αz+x²），实时展示恒定负散度 -(λ+α) 与三重平衡点 (0,0,0) 及 (±√α,0,1)，verify_shimizu_morioka.py 完成全部 42 组滑块参数网格有界性验证。

## V2 独立评审与 V3 修复复验

独立评审 #3 PASS（全部 42 组 2D 参数有界 R_max=2.711，ODE 与散度精确），建议扩展验证脚本至全 42 点并在卡片补列原点鞍点 (0,0,0)；V3 已全部完成并复验通过。

## 权威参考资料

- [Shimizu, T. & Morioka, N. (1980). On the bifurcation of a symmetric limit cycle to an asymmetric one in a simple model. Physics Letters A](https://doi.org/10.1016/0375-9601(80)90466-1)
- [Shilnikov, A. L. (1993). On bifurcations of the Lorenz attractor in the Shimizu-Morioka model. Physica D](https://doi.org/10.1016/0167-2789(93)90259-4)
- [Lorenz-like attractors — Scholarpedia](http://www.scholarpedia.org/article/Lorenz_attractor)
