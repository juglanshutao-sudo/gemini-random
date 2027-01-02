# 滑动窗口计数器 vs 固定窗口、滑动日志、令牌桶与漏桶限流器边界突发对照实验

- **项目 ID**: `sliding-window-counter-vs-token-bucket-leaky-log-ratelimit-lab--gem114m1--p12`
- **所属批次**: `20270102-gem-114m1`（槽位 `P12`）
- **分类**: D. 探索研发与对照基准实验室
- **当前状态**: 已完成（`V3`，独立评审 3 份）

## 简介与核心验证

12 种子边界突发流量对照实验（limit=50, window=1.0s, 5 基线，df=11, t_crit=2.201）：滑动窗口计数器以 O(1) 内存（3 单位 vs 滑动日志 50 单位）将固定窗口 100.0% 边界超发降至 29.0%（t=52.22），亦显著低于令牌桶/漏桶的 36.0%（t=5.07），但在集中边界突发下仍存在非零近似超发（对比精确滑动日志 0.0%）。官方结论：有条件成立。

## 探索实验与官方结论

- **官方结论标签**：`有条件成立`
- **实验协议**：12 组固定随机种子、多基线对照、双侧配对 $t$ 检验（$\text{df}=11, t_{\text{crit}}=2.201$）、3 次中位数防抖计时与结果持久化至 `results.json`。
- **独立评审**：3 名独立只读子智能体评审完成代码、方法学与图表视觉复验。

![Benchmark Plot](benchmark_plot.png)

## 运行与验证

```bash
python3 experiment.py
```

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 3 名独立只读子智能体评审。
- **V3**: 综合 3 名独立评审意见：补齐第 5 基线 LeakyBucket、修复 Panel B 误差棒负区延伸（预热+3 次中位数计时+下界钳位）、修正文档对超发率的精确描述并新增 TokenBucket vs SWC 配对 t 检验，重跑并视觉复验图表通过，官方结论「有条件成立」。

## 权威参照

- [Cloudflare Blog — How We Built Rate Limiting Capable of Scaling to Millions of Domains](https://blog.cloudflare.com/counting-things-a-lot-of-different-things/)
- [IETF RFC 2697 / GCRA — Token Bucket & Generic Cell Rate Algorithm](https://www.rfc-editor.org/rfc/rfc2697)
- [Stripe Engineering — Scaling Your API with Rate Limiters](https://stripe.com/blog/rate-limiters)
