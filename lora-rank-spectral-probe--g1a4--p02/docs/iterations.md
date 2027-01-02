# 迭代记录（V0–V3） · lora-rank-spectral-probe--g1a4--p02

- **V0（立项与参照研究）**：完成 3 个真实优秀开源参照分析与差距对照，登记槽位 `P02`。
- **V1（核心可运行原型与首轮自测）**：完成端到端核心实现、自动化测试与首批实测证据。
- **V2（独立评审整改与复验）**：V2 fixes: (1) Eliminated test-set LR leakage via strict train/val/test split; (2) Enforced exact parameter parity via r_eff=min(r, d_in, d_out) (r=8: 1700 params across all LoRA methods); (3) Fixed authentic rsLoRA scaling (alpha/sqrt(r_eff)); (4) Added PiSSA (Weight-SVD) baseline, 5-seed runs, steps-to-70% convergence metric (29.0 vs 46.0 steps at r=4), and full-rank shift counterexample.
- **V3（收口打磨与证据齐备）**：全部自动化测试通过，补齐审计文档、目录元数据与复现命令。
