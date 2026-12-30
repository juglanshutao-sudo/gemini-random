# TD(0) 与 TD(λ) 资格迹预测仿真器

- **批次 / 槽位**: `20261230-g21a` / `P14`
- **分类**: `E` ｜ **探索研发**: `False` ｜ **真实需求**: `False`
- **入口**: `src/td_lambda.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `not_applicable_cli_only`

## 简介

在 5 状态随机游走马尔可夫奖励过程上实现累积迹与替代迹在线/离线 TD(λ) 及带折扣 Monte Carlo 预测，验证离线 TD(1) 与每次访问 MC 的精确数值等价。

## 核心机制

补充 λ/γ/α 边界校验、MC 折扣因子 γ 支持与固定回合列表离线更新接口。

## V2 基准与测试结果

离线 TD(1) 与离线每次访问 MC 在 γ=0.9 下误差 < 1e-12 精确等价，异常 λ=1.5 正确抛出 ValueError。

## V2 独立对抗评审整改摘要

- 新增 0<=lam<=1、0<=gamma<=1、alpha>0 校验与 MC 折扣回报。
- 新增 offline=True 批更新与 run_td_lambda_on_episodes 精确等价测试。

## 参考项目与文献

- http://incompleteideas.net/papers/sutton-88-with-erratum.pdf
- http://incompleteideas.net/book/the-book-2nd.html
- http://incompleteideas.net/book/bookdraft2018jan1.pdf
- http://www.scholarpedia.org/article/TD-learning
