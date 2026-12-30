# 探索实验：页面置换策略 FIFO vs Clock vs LRU vs LFU (`page-replacement-fifo-lru-clock-lfu-lab--gem25f2--p11`)

- **批次**：`20261230-gem-25f2`（槽位 `P11`）
- **类别**：`E` — 探索研发与实证基准实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方结论**：`成立`

## 简介
12 种子实证对比 FIFO、Clock、LRU 与 LFU 在 Zipfian 热点集（α=1.15）与循环扫描+热点集（扫描长度 76>容量 64）两类负载下的命中率；Zipf 下 LRU/Clock 相对 FIFO 提升 +8.37%/+6.37%，扫描污染下 LFU 领先 LRU +11.7 个百分点。官方结论：成立。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 3 名独立子智能体只读代码与方法学审查。
- **V3**：根据 3 名独立评审意见对齐 H1 注释与代码阈值，并将 --self-test 升级为 Clock 与 LFU 精确命中率断言，12 种子结论稳定为「成立」。

## 参考资料
- [Belady (1966), A Study of Replacement Algorithms for a Virtual-Storage Computer, IBM Systems Journal](https://ieeexplore.ieee.org/document/5388441)
- [Corbato (1968), A Paging Experiment with the Multics System (Clock Algorithm)](https://multicians.org/paging-experiment.html)
- [Operating Systems: Three Easy Pieces — Beyond Physical Memory: Policies (Arpaci-Dusseau)](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys-policy.pdf)
