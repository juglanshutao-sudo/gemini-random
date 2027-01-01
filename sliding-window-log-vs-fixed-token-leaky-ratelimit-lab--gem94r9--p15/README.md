# 滑动窗口日志限流 vs 固定窗口 / 令牌桶 / 漏桶 GCRA 边界突发 12 种子对照实验

- **项目 ID**：`sliding-window-log-vs-fixed-token-leaky-ratelimit-lab--gem94r9--p15`
- **批次**：`20270101-gem-94r9`（槽位 `P15` / 分类 `D - 探索性算法与系统基准实验`）
- **入口文件**：`experiment.py`
- **独立评审数**：3 名
- **官方结论**：`有条件成立`

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201, R=50 req/s）：跨窗口边界突发负载下 SlidingLog 与 LeakyGCRA（burst_tol=5）均达成 0.0% 1 秒滚动超限，显著优于固定窗口（75.0%, t=-13.58）与令牌桶（30.3%, t=-16.79），但 SlidingLog 状态槽位达 50 vs 2（25.0x 内存）且延迟为 2.16x（t=+1.26）；官方结论：有条件成立。

## V3 评审修复与复验记录

响应 Reviewer-C 评审修复：在 results.json 补全 12 种子逐条 records，改为动态计算内存倍率（25.0x）并在 verdict_note 中补充 LeakyGCRA（0.0% 超限、2 槽位、burst_tol=5）与延迟 t 统计量。

## 权威参照

- [Cloudflare Blog: How We Built Rate Limiting Capable of Scaling to Millions of Domains](https://blog.cloudflare.com/counting-things-a-lot-of-different-things/)
- [Stripe Engineering: Scaling Your API with Rate Limiters](https://stripe.com/blog/rate-limiters)
- [ITU-T Recommendation I.371 / ATM Forum: Generic Cell Rate Algorithm (GCRA)](https://www.itu.int/rec/T-REC-I.371)
