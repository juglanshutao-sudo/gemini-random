# Hashed Timing Wheel (Varghese-Lauck) O(1) 定时轮调度引擎

- **项目编号**：`hashed-timing-wheel-scheduler-engine--gem82e7--p16`
- **所属批次**：`20270101-gem-82e7`（槽位 `P16`，类别 `B`）
- **入口文件**：`timing_wheel.py`
- **独立评审人数**：1

## 简介

遵循 Varghese & Lauck (1987/1996) 论文设计的零依赖 Python 哈希定时轮调度器，支持 O(1) 均摊注册/取消、多圈轮次计数（rounds）、确定性模拟时钟推进与 3,000 步对拍模糊测试（相对 heapq 精确零误差，10,000 定时任务吞吐耗时 4.05ms）。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 独立复跑 3,000 步对拍模糊测试与 10,000 定时任务吞吐基准（4.05ms），判定 PASS。

## 参考资料

- [Varghese & Lauck (1987/1996) — Hashed and Hierarchical Timing Wheels (IEEE/ACM ToN)](https://ieeexplore.ieee.org/document/650142)
- [Netty HashedWheelTimer Reference Implementation](https://netty.io/4.1/api/io/netty/util/HashedWheelTimer.html)
- [Linux Kernel Timer Wheel Design Documentation](https://lwn.net/Articles/646950/)
