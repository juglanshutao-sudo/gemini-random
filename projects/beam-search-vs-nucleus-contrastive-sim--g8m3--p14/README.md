# Autoregressive Decoding Lab: Greedy vs Beam vs Top-p vs Contrastive Search

- **批次 / 槽位**: `20261230-g8m3` / `P14`
- **类别 / 标签**: `E` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/decoding_sim.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Controlled autoregressive decoding simulator comparing Greedy, EOS-aware Beam Search, Nucleus (Top-p), and full-prefix Contrastive Search on degeneration and diversity metrics.

## 核心机制

EOS-aware Beam Search termination, full-prefix cosine degeneration penalty in Contrastive Search, distinct-n & repetition-n evaluation, and top_k/alpha parameter guards.

## V2–V3 实测结果与验收结论

Contrastive Search achieves distinct_2=1.000, rep_3=0.000 vs Greedy rep_3=0.915 and Beam Search rep_3=0.936 on high-loop logits.

## V2 独立对抗评审整改摘要

- Made Beam Search EOS-aware and upgraded Contrastive Search to full-prefix cosine similarity.
- Added top_k and alpha validation guards.

## 参考项目与文献

- https://github.com/yxuansu/SimCTG
- https://github.com/menhguin/minp_paper
- https://github.com/davidheineman/decoding-vizualizer
- https://github.com/YecanLee/Decoding-Decoded
