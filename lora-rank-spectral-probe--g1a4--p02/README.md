# P02 · LoRA Rank Spectral Probe (`lora-rank-spectral-probe--g1a4--p02`)

> 批次 `20261230-g1a4` · 类别：**E/F AI与科研** · 标签：**探索研发** · 当前阶段：**V1（待独立三评审与V2–V3深化）**

## 1. 研究问题与可证伪假设
- **核心问题**：在固定参数预算（$r \in \{1,2,4,8\}$）且消除学习率混淆（每方法独立网格调优 LR）的受控多任务漂移实验下，采用校准梯度 SVD 初始化的 Spectral-LoRA 相比标准 LoRA（Kaiming-A / Zero-B）与全量微调，在目标任务适应精度与旧任务灾难性遗忘之间表现如何？
- **假设**：Spectral-LoRA 在低秩 $r \le 4$ 时收敛更快、适应精度更高，且能降低旧任务（Task A）遗忘率。

## 2. 优秀参照与差距对照
| 参照项目 | 链接 | 查看方式 | 借鉴能力 | 当前差距 |
| --- | --- | --- | --- | --- |
| LoRA-One | https://github.com/YuanheZ/LoRA-One | 论文与代码说明 | 单步梯度 SVD 初始化与最优秩-r步匹配 | 当前在纯 NumPy 3层 MLP 合成基准验证，未在 Transformer LLM 实测 |
| PiSSA | https://github.com/GraphPKU/PiSSA | 论文与仓库说明 | 主奇异子空间分解与残差冻结对比 | 未实现权重 SVD（PiSSA）同台对照（计划 V2 补充） |
| Hugging Face PEFT | https://github.com/huggingface/peft/blob/main/docs/source/package_reference/lora.md | API 文档 | rsLoRA $\alpha/\sqrt{r}$ 缩放规范 | 尚未集成正则化正交约束（OPLoRA） |

## 3. 实测结果摘要（V1，3 种子均值 ± 标准差）
- **Task-B 适应精度**：Spectral-LoRA 在全部秩上均超越 Vanilla LoRA：`r=1` (`0.692` vs `0.638`)、`r=2` (`0.772` vs `0.747`)、`r=4` (`0.831` vs `0.788`，以 22.4% 参数超越 Full FT `0.814`)、`r=8` (`0.843` vs `0.804`)。
- **灾难性遗忘（部分反驳原假设）**：Spectral-LoRA **并未降低**旧任务遗忘（`r=1` 遗忘 `+0.500` 略高于 Vanilla `+0.461`，`r=2..8` 双方持平约 `0.53–0.55`），说明梯度 SVD 初始化仅提升新任务优化效率，本身不提供抗遗忘正交保护。
- **已发现待修缺陷（进入 V2）**：`r=8` 时输出层 `W3` 形状 `(48,6)` 导致 SVD 有效秩截断为 6，参数量与 Vanilla LoRA（1808 vs 1700）未完全对齐，将在 V2 统一按 `min(r, d_in, d_out)` 对齐。
- **研究结论标签**：**仅部分获得支持（适应精度与低秩收益获支持；抗遗忘假设被实验反驳）**。

## 4. 运行与复现
```bash
python3 src/train_bench.py --out evidence/lora_results.json
python3 src/plot_lora.py
python3 -m unittest tests/test_gradients.py -v
```
