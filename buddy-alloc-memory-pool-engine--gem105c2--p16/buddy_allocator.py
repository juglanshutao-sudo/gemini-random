import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class BlockInfo:
    offset: int
    order: int
    block_size: int
    requested_size: int
    tag: str = ""


class BuddyAllocator:
    """Power-of-2 Binary Buddy Memory Pool Allocator with XOR buddy coalescing."""

    def __init__(self, total_size: int = 1024, min_block_size: int = 16):
        if total_size <= 0 or (total_size & (total_size - 1)) != 0:
            raise ValueError("total_size must be a positive power of 2")
        if min_block_size <= 0 or (min_block_size & (min_block_size - 1)) != 0:
            raise ValueError("min_block_size must be a positive power of 2")
        if min_block_size > total_size:
            raise ValueError("min_block_size cannot exceed total_size")
        self.total_size = total_size
        self.min_block_size = min_block_size
        self.max_order = int(math.log2(total_size // min_block_size))
        self.free_lists: Dict[int, List[int]] = {o: [] for o in range(self.max_order + 1)}
        self.free_lists[self.max_order].append(0)
        self.allocated: Dict[int, BlockInfo] = {}
        self.split_count = 0
        self.coalesce_count = 0

    def _size_to_order(self, size: int) -> int:
        if size <= 0:
            raise ValueError("allocation size must be positive")
        if size > self.total_size:
            return -1
        blocks_needed = max(1, (size + self.min_block_size - 1) // self.min_block_size)
        order = (blocks_needed - 1).bit_length()
        return order if order <= self.max_order else -1

    def alloc(self, size: int, tag: str = "") -> Optional[int]:
        target_order = self._size_to_order(size)
        if target_order < 0:
            return None
        found_order = None
        for o in range(target_order, self.max_order + 1):
            if self.free_lists[o]:
                found_order = o
                break
        if found_order is None:
            return None
        self.free_lists[found_order].sort()
        offset = self.free_lists[found_order].pop(0)
        while found_order > target_order:
            found_order -= 1
            buddy_offset = offset + (self.min_block_size << found_order)
            self.free_lists[found_order].append(buddy_offset)
            self.split_count += 1
        block_size = self.min_block_size << target_order
        self.allocated[offset] = BlockInfo(offset, target_order, block_size, size, tag)
        return offset

    def free(self, offset: int) -> bool:
        info = self.allocated.pop(offset, None)
        if info is None:
            return False
        order = info.order
        cur = offset
        while order < self.max_order:
            block_size = self.min_block_size << order
            buddy = cur ^ block_size
            if buddy in self.free_lists[order]:
                self.free_lists[order].remove(buddy)
                cur = min(cur, buddy)
                order += 1
                self.coalesce_count += 1
            else:
                break
        self.free_lists[order].append(cur)
        self.free_lists[order].sort()
        return True

    def stats(self) -> Dict[str, float]:
        used_blocks = sum(b.block_size for b in self.allocated.values())
        requested = sum(b.requested_size for b in self.allocated.values())
        free_total = sum((self.min_block_size << o) * len(lst) for o, lst in self.free_lists.items())
        largest_free = max(
            ((self.min_block_size << o) for o, lst in self.free_lists.items() if lst),
            default=0,
        )
        internal_frag = (used_blocks - requested) / used_blocks if used_blocks > 0 else 0.0
        external_frag = 1.0 - (largest_free / free_total) if free_total > 0 else 0.0
        return {
            "total_size": self.total_size,
            "used_block_bytes": used_blocks,
            "requested_bytes": requested,
            "free_bytes": free_total,
            "largest_free_block": largest_free,
            "internal_frag_ratio": round(internal_frag, 4),
            "external_frag_ratio": round(external_frag, 4),
            "split_count": self.split_count,
            "coalesce_count": self.coalesce_count,
            "active_allocations": len(self.allocated),
        }

    def verify_invariants(self) -> Tuple[bool, str]:
        segments = []
        for b in self.allocated.values():
            if b.offset % b.block_size != 0:
                return False, f"Unaligned allocated block at {b.offset} for size {b.block_size}"
            segments.append((b.offset, b.offset + b.block_size))
        for o, lst in self.free_lists.items():
            sz = self.min_block_size << o
            free_set = set(lst)
            for off in lst:
                if off % sz != 0:
                    return False, f"Unaligned free block at {off} for size {sz}"
                if o < self.max_order and (off ^ sz) in free_set:
                    return False, f"Uncoalesced buddy pair at {off} and {off ^ sz} (order {o})"
                segments.append((off, off + sz))
        segments.sort()
        cursor = 0
        for start, end in segments:
            if start != cursor:
                return False, f"Gap or overlap at {cursor} vs {start}"
            cursor = end
        if cursor != self.total_size:
            return False, f"Total coverage {cursor} != {self.total_size}"
        return True, "OK"
