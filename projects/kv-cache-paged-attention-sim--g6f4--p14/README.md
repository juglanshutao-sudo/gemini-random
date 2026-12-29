# LLM KV-Cache PagedAttention, Prefix Caching & CoW Simulator

- **Batch**: `20261230-g6f4` | **Slot**: `P14` | **Category**: `E`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/paged_kv_sim.py`
- **Reviewers**: 1 independent reviewer (Interactive/AI/Systems)
- **Visual Verification**: `not_applicable_cli`

## Summary
Discrete block-level simulator modeling Contiguous KV allocation vs PagedAttention vs Hash-based Prefix Caching with Beam-Search Copy-on-Write (CoW).

## Core Mechanism
Block-table allocator with reference-counted shared prefix blocks, fork_sequence() CoW block duplication on mutation, duplicate seq_id guard, and atomic OOM prefix_hits rollback.

## Verified V2/V3 Benchmark & Test Results
Contiguous admitted=16 (waste_ratio=0.3213) -> Paged (no prefix) admitted=21 -> Paged+Prefix+CoW admitted=40 (effective_compression=1.904, prefix_block_hits=234); beam_fork_cow_demo used_blocks=3, cow_copies=1.

## Verified References
- https://arxiv.org/abs/2309.06180
- https://github.com/vllm-project/vllm
- https://github.com/vllm-project/vllm/blob/main/docs/design/prefix_caching.md
- https://arxiv.org/abs/2312.07104
