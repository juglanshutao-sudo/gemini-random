# 隐马尔可夫模型离散状态解码（Forward-Backward/Viterbi/Greedy/Prior）12 种子对照实验室

- **批次 / 槽位**：`20261231-gem-39h6` / `P13`
- **类别**：D（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审**：3 人次（已完成 V0—V3 闭环）

## 项目摘要

在 12 种子 4 状态高斯发射 HMM（K=4, T=200）上对比 4 种解码策略。Forward-Backward 逐点准确率 80.4% 显著高于局部贪心（66.8%, t=11.43）与平稳先验（29.9%, t=25.58），Viterbi 联合对数概率在 12/12 种子严格大于等于 FB（均值 +8.33），但 FB 相对 Viterbi（79.2%）的 +1.25% 逐点优势在 N=12 下未达显著（t=1.27）。官方结论：有条件成立。

## 官方结论

**有条件成立**

![Benchmark Plot](./benchmark_plot.png)

## V3 评审修复与复验

3 名独立评审全部 PASS：确认 logsumexp 数值稳定、Viterbi 联合概率 12/12 种子严格占优且「有条件成立」结论与数据完全匹配，视觉修复误差棒文字标注位置。

## 权威参照

- [Rabiner, L. R. (1989) — A Tutorial on Hidden Markov Models and Selected Applications in Speech Recognition, Proc. IEEE](https://ieeexplore.ieee.org/document/18626)
- [Forney, G. D. (1973) — The Viterbi Algorithm, Proceedings of the IEEE 61(3)](https://ieeexplore.ieee.org/document/1450960)
- [Bishop, C. M. (2006) — Pattern Recognition and Machine Learning, Ch. 13 Sequential Data](https://www.microsoft.com/en-us/research/publication/pattern-recognition-machine-learning/)
