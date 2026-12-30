# 贝叶斯优化采集函数实验室 (EI vs GP-UCB vs PI vs Thompson Sampling)

- **槽位 / 批次**: `P04` / `20261230-g18x`
- **分类**: `E` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在完全一致的 Exact GP（RBF 核, lengthscale=0.22）代理模型与固定预算（n_init=6, n_steps=28, 12 种子）下，跨无噪 Branin-2D、含噪 Branin-2D 与多峰 Ackley-2D 对比期望改善（EI）、置信上界（GP-UCB, β=2.5）、改善概率（PI, ξ=0.01）、汤普森采样（Thompson）与 Random 的简单遗憾、Wilcoxon 显著性检验及单步耗时。

## 核心机制

共享初始采样集与 Exact GP 后验更新以隔离采集函数自身差异；引入配对 Wilcoxon 符号秩检验量化相对 Random 的统计显著性，揭示 PI 在多峰函数上的过度开发陷阱。

## V2–V3 实测结果与验收结论

12 种子实测：branin_clean 终值遗憾 PI（0.0215）< EI（0.0319）< Thompson（0.0374）< GP-UCB（0.0396）≪ Random（1.1326），全部 p=0.00024；branin_noisy 同样全员显著优于 Random（p=0.00024）。但 multimodal_2d 下发生显著分化：Thompson（0.1162, p=0.00464, 5.75 ms/step）、GP-UCB（0.1208, p=0.00024, 0.298 ms/step）与 EI（0.1983, p=0.00073, 0.395 ms/step）大幅领先，而 PI（1.3609, p=0.15063）因过度开发与 Random（1.9438）无统计显著差异。

## V2 独立对抗评审整改摘要

- 新增配对 Wilcoxon p 值表（vs Random）与 12 种子中位数/IQR 遗憾带，定量证实 PI 在多峰任务上的失效。
- 修正 Thompson 采样后验协方差 Cholesky 数值抖动并记录单步延迟（GP-UCB/EI/PI ~0.3–0.4 ms vs Thompson ~5.75 ms）。
- 完成 view_file 实图复验，曲线、阴影带与耗时柱状图清晰可读（注：Random 耗时 0.001 ms/step 在 2 位小数柱状标签上显示为 0.00 ms）。

## 参考项目与文献

- https://arxiv.org/abs/0912.3995
- https://www.ressources-actuarielles.net/ext/isfa/1226.nsf/9c8e3fd4d8874d60c1257052003eced6/f84f7ac703bf5862c12576d8002f5259/$file/jones98.pdf
- https://arxiv.org/abs/1807.02811
- https://archive.botorch.org/v/latest/api/acquisition.html
