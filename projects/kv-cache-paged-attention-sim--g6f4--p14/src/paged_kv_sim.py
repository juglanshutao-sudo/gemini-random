"""LLM KV-Cache PagedAttention Block Allocator & Copy-on-Write Prefix-Sharing Simulator (V2)."""

from __future__ import annotations
import json
from dataclasses import dataclass
from pathlib import Path
import numpy as np


@dataclass
class PhysicalBlock:
    block_id: int
    ref_cnt: int = 0
    prefix_hash: tuple[int, ...] | None = None


class PagedKVAllocator:
    def __init__(self, num_blocks: int, block_size: int = 16, enable_prefix_cache: bool = True) -> None:
        if num_blocks <= 0 or block_size <= 0:
            raise ValueError("num_blocks and block_size must be positive")
        self.num_blocks = num_blocks
        self.block_size = block_size
        self.enable_prefix_cache = enable_prefix_cache
        self.blocks = [PhysicalBlock(i) for i in range(num_blocks)]
        self.free_ids = list(range(num_blocks))
        self.prefix_index: dict[tuple[int, ...], int] = {}
        self.seq_tables: dict[int, list[int]] = {}
        self.seq_lengths: dict[int, int] = {}
        self.cow_copies = 0
        self.prefix_hits = 0

    def _alloc_block(self) -> int:
        if not self.free_ids:
            raise MemoryError("KV cache physical block pool exhausted")
        bid = self.free_ids.pop()
        self.blocks[bid].ref_cnt = 1
        self.blocks[bid].prefix_hash = None
        return bid

    def allocate_sequence(self, seq_id: int, tokens: list[int]) -> bool:
        if seq_id in self.seq_tables:
            raise ValueError(f"Sequence {seq_id} already allocated; free it first.")
        table: list[int] = []
        n_full = len(tokens) // self.block_size
        rem = len(tokens) % self.block_size
        local_hits = 0
        try:
            for b_idx in range(n_full):
                key = tuple(tokens[: (b_idx + 1) * self.block_size])
                if self.enable_prefix_cache and key in self.prefix_index:
                    bid = self.prefix_index[key]
                    self.blocks[bid].ref_cnt += 1
                    local_hits += 1
                    table.append(bid)
                else:
                    bid = self._alloc_block()
                    if self.enable_prefix_cache:
                        self.blocks[bid].prefix_hash = key
                        self.prefix_index[key] = bid
                    table.append(bid)
            if rem > 0:
                table.append(self._alloc_block())
        except MemoryError:
            for bid in table:
                self._dec_ref(bid)
            return False
        self.prefix_hits += local_hits
        self.seq_tables[seq_id] = table
        self.seq_lengths[seq_id] = len(tokens)
        return True

    def fork_sequence(self, src_id: int, dst_id: int) -> None:
        """Beam-search / parallel-sampling fork: shares all physical blocks with ref_cnt++ (CoW on append)."""
        if src_id not in self.seq_tables:
            raise KeyError(f"Unknown source sequence {src_id}")
        if dst_id in self.seq_tables:
            raise ValueError(f"Destination sequence {dst_id} already allocated")
        src_table = self.seq_tables[src_id]
        for bid in src_table:
            self.blocks[bid].ref_cnt += 1
        self.seq_tables[dst_id] = list(src_table)
        self.seq_lengths[dst_id] = self.seq_lengths[src_id]

    def append_token(self, seq_id: int) -> bool:
        length = self.seq_lengths[seq_id]
        table = self.seq_tables[seq_id]
        if length % self.block_size == 0:
            try:
                table.append(self._alloc_block())
            except MemoryError:
                return False
        else:
            last_bid = table[-1]
            if self.blocks[last_bid].ref_cnt > 1:
                try:
                    new_bid = self._alloc_block()
                except MemoryError:
                    return False
                self._dec_ref(last_bid)
                table[-1] = new_bid
                self.cow_copies += 1
        self.seq_lengths[seq_id] = length + 1
        return True

    def _dec_ref(self, bid: int) -> None:
        blk = self.blocks[bid]
        blk.ref_cnt -= 1
        if blk.ref_cnt == 0:
            if blk.prefix_hash is not None and self.prefix_index.get(blk.prefix_hash) == bid:
                del self.prefix_index[blk.prefix_hash]
            blk.prefix_hash = None
            self.free_ids.append(bid)

    def free_sequence(self, seq_id: int) -> None:
        for bid in self.seq_tables.pop(seq_id, []):
            self._dec_ref(bid)
        self.seq_lengths.pop(seq_id, None)

    def used_blocks(self) -> int:
        return self.num_blocks - len(self.free_ids)


def run_simulation(seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    total_slots = 4096
    block_size = 16
    num_blocks = total_slots // block_size
    max_seq_len = 256
    shared_sys = list(range(1000, 1000 + 96))

    requests = []
    for i in range(40):
        user_len = int(rng.integers(16, 64))
        gen_len = int(rng.integers(16, 80))
        prompt = shared_sys + rng.integers(1, 900, size=user_len).tolist()
        requests.append((i, prompt, gen_len))

    contig_admitted = total_slots // max_seq_len
    contig_actual_tokens = sum(len(p) + g for _, p, g in requests[:contig_admitted])
    contig_waste = 1.0 - contig_actual_tokens / (contig_admitted * max_seq_len)

    results = {"contiguous": {"admitted_concurrent": contig_admitted, "waste_ratio": round(contig_waste, 4)}}
    for name, prefix_on in [("paged_no_prefix", False), ("paged_prefix_cow", True)]:
        alloc = PagedKVAllocator(num_blocks, block_size=block_size, enable_prefix_cache=prefix_on)
        admitted = 0
        logical_tokens = 0
        for sid, prompt, gen_len in requests:
            if not alloc.allocate_sequence(sid, prompt):
                break
            ok = True
            for _ in range(gen_len):
                if not alloc.append_token(sid):
                    ok = False
                    break
            if not ok:
                alloc.free_sequence(sid)
                break
            admitted += 1
            logical_tokens += len(prompt) + gen_len
        phys_slots = alloc.used_blocks() * block_size
        results[name] = {
            "admitted_concurrent": admitted,
            "used_blocks": alloc.used_blocks(),
            "logical_tokens": logical_tokens,
            "effective_compression": round(logical_tokens / max(phys_slots, 1), 3),
            "prefix_block_hits": alloc.prefix_hits,
            "cow_copies": alloc.cow_copies,
        }

    # Parallel-sampling fork CoW micro-benchmark
    cow_alloc = PagedKVAllocator(num_blocks=32, block_size=16, enable_prefix_cache=True)
    cow_alloc.allocate_sequence(0, list(range(20)))  # 1 full + 1 partial block
    cow_alloc.fork_sequence(0, 1)
    cow_alloc.append_token(1)  # triggers CoW on shared partial block!
    results["beam_fork_cow_demo"] = {"used_blocks": cow_alloc.used_blocks(), "cow_copies": cow_alloc.cow_copies}
    return results


if __name__ == "__main__":
    res = run_simulation()
    out = Path(__file__).resolve().parent.parent / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))
