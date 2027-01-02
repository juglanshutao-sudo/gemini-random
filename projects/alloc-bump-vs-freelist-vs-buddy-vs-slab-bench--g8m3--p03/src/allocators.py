"""Byte-accurate memory allocator simulators: Bump, Free-List, Binary Buddy, and O(1) Slab."""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class AllocBlock:
    addr: int
    req_size: int
    alloc_size: int


def _check_size(size: int) -> None:
    if size <= 0:
        raise ValueError(f"Allocation size must be positive, got {size}")


class BumpAllocator:
    """Linear pointer-bump arena (O(1) alloc, no individual free; reset-only)."""

    def __init__(self, capacity: int = 1 << 20, align: int = 8):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.align = align
        self.offset = 0
        self.live: dict[int, AllocBlock] = {}
        self.peak_reserved = 0

    def alloc(self, size: int) -> tuple[int | None, int]:
        _check_size(size)
        aligned = ((size + self.align - 1) // self.align) * self.align
        if self.offset + aligned > self.capacity:
            return None, 1
        addr = self.offset
        self.offset += aligned
        self.live[addr] = AllocBlock(addr, size, aligned)
        self.peak_reserved = max(self.peak_reserved, self.offset)
        return addr, 1

    def free(self, addr: int) -> int:
        self.live.pop(addr, None)
        if not self.live:
            self.offset = 0
        return 1

    def stats(self) -> dict[str, float]:
        req = sum(b.req_size for b in self.live.values())
        allocated = sum(b.alloc_size for b in self.live.values())
        free_total = self.capacity - self.offset
        dead_in_arena = self.offset - allocated
        int_frag = (allocated - req) / allocated if allocated > 0 else 0.0
        # Unreclaimed dead space stranded behind bump pointer / total non-live bytes
        unreclaimed_waste = dead_in_arena / max(free_total + dead_in_arena, 1)
        return {
            "internal_frag": int_frag,
            "external_frag": unreclaimed_waste,
            "peak_reserved": float(self.peak_reserved),
        }


class FreeListAllocator:
    """Best-fit explicit free-list with immediate boundary coalescing & 16B header."""

    HEADER = 16

    def __init__(self, capacity: int = 1 << 20, align: int = 8):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.align = align
        self.free_blocks: list[tuple[int, int]] = [(0, capacity)]
        self.live: dict[int, AllocBlock] = {}
        self.peak_reserved = 0

    def alloc(self, size: int) -> tuple[int | None, int]:
        _check_size(size)
        needed = ((size + self.HEADER + self.align - 1) // self.align) * self.align
        best_i = -1
        best_sz = self.capacity + 1
        steps = 0
        for i, (_, bsz) in enumerate(self.free_blocks):
            steps += 1
            if bsz >= needed and bsz < best_sz:
                best_sz = bsz
                best_i = i
                if bsz == needed:
                    break
        if best_i == -1:
            return None, max(steps, 1)
        addr, bsz = self.free_blocks.pop(best_i)
        rem = bsz - needed
        if rem >= self.HEADER + self.align:
            self.free_blocks.insert(best_i, (addr + needed, rem))
            actual = needed
        else:
            actual = bsz
        self.live[addr] = AllocBlock(addr, size, actual)
        used = sum(b.alloc_size for b in self.live.values())
        self.peak_reserved = max(self.peak_reserved, used)
        return addr, steps

    def free(self, addr: int) -> int:
        blk = self.live.pop(addr, None)
        if blk is None:
            return 1
        lo, hi = 0, len(self.free_blocks)
        steps = 1
        while lo < hi:
            mid = (lo + hi) // 2
            steps += 1
            if self.free_blocks[mid][0] < blk.addr:
                lo = mid + 1
            else:
                hi = mid
        self.free_blocks.insert(lo, (blk.addr, blk.alloc_size))
        if lo + 1 < len(self.free_blocks):
            a0, s0 = self.free_blocks[lo]
            a1, s1 = self.free_blocks[lo + 1]
            if a0 + s0 == a1:
                self.free_blocks[lo] = (a0, s0 + s1)
                self.free_blocks.pop(lo + 1)
                steps += 1
        if lo > 0:
            a0, s0 = self.free_blocks[lo - 1]
            a1, s1 = self.free_blocks[lo]
            if a0 + s0 == a1:
                self.free_blocks[lo - 1] = (a0, s0 + s1)
                self.free_blocks.pop(lo)
                steps += 1
        return steps

    def stats(self) -> dict[str, float]:
        req = sum(b.req_size for b in self.live.values())
        allocated = sum(b.alloc_size for b in self.live.values())
        free_total = sum(s for _, s in self.free_blocks)
        largest = max((s for _, s in self.free_blocks), default=0)
        int_frag = (allocated - req) / allocated if allocated > 0 else 0.0
        ext_frag = (1.0 - largest / free_total) if free_total > 0 else 0.0
        return {
            "internal_frag": int_frag,
            "external_frag": ext_frag,
            "peak_reserved": float(self.peak_reserved),
        }


class BuddyAllocator:
    """Binary Buddy Allocator (power-of-2 min_block to power-of-2 capacity)."""

    def __init__(self, capacity: int = 1 << 20, min_block: int = 32):
        if capacity <= 0 or (capacity & (capacity - 1)) != 0:
            raise ValueError("Capacity must be a positive power of 2")
        if min_block <= 0 or (min_block & (min_block - 1)) != 0 or min_block > capacity:
            raise ValueError("min_block must be a positive power of 2 <= capacity")
        self.capacity = capacity
        self.min_order = int(math.log2(min_block))
        self.max_order = int(math.log2(capacity))
        self.free_lists: dict[int, set[int]] = {o: set() for o in range(self.min_order, self.max_order + 1)}
        self.free_lists[self.max_order].add(0)
        self.live: dict[int, AllocBlock] = {}
        self.peak_reserved = 0

    def _order_for(self, size: int) -> int:
        need = max(size, 1 << self.min_order)
        return max(self.min_order, math.ceil(math.log2(need)))

    def alloc(self, size: int) -> tuple[int | None, int]:
        _check_size(size)
        order = self._order_for(size)
        if order > self.max_order:
            return None, 1
        cur = order
        steps = 1
        while cur <= self.max_order and not self.free_lists[cur]:
            cur += 1
            steps += 1
        if cur > self.max_order:
            return None, steps
        addr = self.free_lists[cur].pop()
        while cur > order:
            cur -= 1
            buddy = addr + (1 << cur)
            self.free_lists[cur].add(buddy)
            steps += 1
        alloc_sz = 1 << order
        self.live[addr] = AllocBlock(addr, size, alloc_sz)
        used = sum(b.alloc_size for b in self.live.values())
        self.peak_reserved = max(self.peak_reserved, used)
        return addr, steps

    def free(self, addr: int) -> int:
        blk = self.live.pop(addr, None)
        if blk is None:
            return 1
        order = int(math.log2(blk.alloc_size))
        cur_addr = blk.addr
        steps = 1
        while order < self.max_order:
            buddy = cur_addr ^ (1 << order)
            if buddy in self.free_lists[order]:
                self.free_lists[order].remove(buddy)
                cur_addr = min(cur_addr, buddy)
                order += 1
                steps += 1
            else:
                break
        self.free_lists[order].add(cur_addr)
        return steps

    def stats(self) -> dict[str, float]:
        req = sum(b.req_size for b in self.live.values())
        allocated = sum(b.alloc_size for b in self.live.values())
        free_total = sum(len(s) * (1 << o) for o, s in self.free_lists.items())
        largest = max(((1 << o) for o, s in self.free_lists.items() if s), default=0)
        int_frag = (allocated - req) / allocated if allocated > 0 else 0.0
        ext_frag = (1.0 - largest / free_total) if free_total > 0 else 0.0
        return {
            "internal_frag": int_frag,
            "external_frag": ext_frag,
            "peak_reserved": float(self.peak_reserved),
        }


class SlabAllocator:
    """Finer size-class Slab allocator with true O(1) per-page freelist & committed-page accounting."""

    CLASSES = (32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048)
    PAGE_SIZE = 4096

    def __init__(self, capacity: int = 1 << 20):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.page_alloc = FreeListAllocator(capacity=capacity, align=self.PAGE_SIZE)
        self.page_alloc.HEADER = 0
        # Per-class active pages with free slots (O(1) pop/push, O(1) page removal!)
        self.partial_pages: dict[int, set[int]] = {c: set() for c in self.CLASSES}
        self.page_free_slots: dict[int, list[int]] = {}
        self.page_meta: dict[int, tuple[int, int]] = {}  # page_addr -> (class_size, live_count)
        self.live: dict[int, tuple[AllocBlock, int | None]] = {}
        self.peak_reserved = 0

    def _select_class(self, size: int) -> int | None:
        for c in self.CLASSES:
            if size <= c:
                return c
        return None

    def alloc(self, size: int) -> tuple[int | None, int]:
        _check_size(size)
        cls = self._select_class(size)
        if cls is None:
            addr, steps = self.page_alloc.alloc(size)
            if addr is None:
                return None, steps
            blk = self.page_alloc.live[addr]
            self.live[addr] = (AllocBlock(addr, size, blk.alloc_size), None)
            self._update_peak()
            return addr, steps

        steps = 1
        if not self.partial_pages[cls]:
            p_addr, p_steps = self.page_alloc.alloc(self.PAGE_SIZE)
            steps += p_steps
            if p_addr is None:
                return None, steps
            n_slots = self.PAGE_SIZE // cls
            self.page_free_slots[p_addr] = [p_addr + i * cls for i in range(n_slots - 1, -1, -1)]
            self.page_meta[p_addr] = (cls, 0)
            self.partial_pages[cls].add(p_addr)

        p_addr = next(iter(self.partial_pages[cls]))
        addr = self.page_free_slots[p_addr].pop()
        if not self.page_free_slots[p_addr]:
            self.partial_pages[cls].discard(p_addr)
        _, cnt = self.page_meta[p_addr]
        self.page_meta[p_addr] = (cls, cnt + 1)
        self.live[addr] = (AllocBlock(addr, size, cls), p_addr)
        self._update_peak()
        return addr, steps

    def free(self, addr: int) -> int:
        entry = self.live.pop(addr, None)
        if entry is None:
            return 1
        _, p_addr = entry
        if p_addr is None:
            return self.page_alloc.free(addr)
        cls, cnt = self.page_meta[p_addr]
        cnt -= 1
        self.page_free_slots[p_addr].append(addr)
        steps = 1
        if cnt == 0:
            # O(1) page detachment & return to page allocator
            self.partial_pages[cls].discard(p_addr)
            del self.page_free_slots[p_addr]
            del self.page_meta[p_addr]
            steps += self.page_alloc.free(p_addr)
        else:
            self.page_meta[p_addr] = (cls, cnt)
            self.partial_pages[cls].add(p_addr)
        return steps

    def _update_peak(self) -> None:
        reserved = sum(b.alloc_size for b in self.page_alloc.live.values())
        self.peak_reserved = max(self.peak_reserved, reserved)

    def stats(self) -> dict[str, float]:
        req = sum(b.req_size for b, _ in self.live.values())
        committed = sum(b.alloc_size for b in self.page_alloc.live.values())
        # Committed-page internal fragmentation includes partial-page idle slot slack!
        int_frag = (committed - req) / committed if committed > 0 else 0.0
        p_stats = self.page_alloc.stats()
        return {
            "internal_frag": int_frag,
            "external_frag": p_stats["external_frag"],
            "peak_reserved": float(self.peak_reserved),
        }
