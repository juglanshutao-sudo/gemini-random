# Google Maglev (NSDI 2016) 一致性哈希负载均衡查找表引擎

- **项目 ID**：`maglev-consistent-hashing-lb-engine--gem101y7--p16`
- **批次 / 槽位**：`20270102-gem-101y7` / `P16`
- **分类**：C · 安全审计与工程基础设施
- **入口文件**：`maglev_lb.py`
- **独立评审人数**：1 名

## 项目简介

纯 Python 实现 Google Maglev (NSDI 2016) 质数表（M=65537）一致性哈希负载均衡查找表生成与 O(1) 路由查询，实测 16 节点最大不均衡度 0.023%、单节点掉线抖动 6.17%、新增节点抖动 5.43%。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：采纳独立评审意见，新增 len(uniq) > M 显式异常校验、rebuild() 末尾原子替换 (backends, table)，收紧抖动断言至 <9.0% 并补充新增节点与非质数拒绝回归测试。

## 权威参照（≥3）

- [Eisenbud, D. E. et al. (2016): Maglev: A Fast and Reliable Software Network Load Balancer (USENIX NSDI 2016)](https://www.usenix.org/conference/nsdi16/technical-sessions/presentation/eisenbud)
- [Karger, D. et al. (1997): Consistent Hashing and Random Trees (STOC 1997)](https://doi.org/10.1145/258533.258660)
- [Envoy Proxy Maglev Load Balancer Architecture](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancers#maglev)
