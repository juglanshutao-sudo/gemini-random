import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from allocators import BuddyAllocator, BumpAllocator, FreeListAllocator, SlabAllocator


def test_no_overlapping_live_allocations():
    for cls in (BumpAllocator, FreeListAllocator, BuddyAllocator, SlabAllocator):
        alloc = cls(capacity=65536)
        ranges = []
        for sz in (32, 64, 100, 250, 512, 1024):
            addr, _ = alloc.alloc(sz)
            assert addr is not None
            ranges.append((addr, addr + sz))
        ranges.sort()
        for (_, e1), (s2, _) in zip(ranges, ranges[1:]):
            assert e1 <= s2


def test_buddy_and_freelist_coalesce_fully():
    for cls in (FreeListAllocator, BuddyAllocator):
        alloc = cls(capacity=65536)
        addrs = [alloc.alloc(4096)[0] for _ in range(8)]
        for a in addrs:
            alloc.free(a)
        # After full free, full 65536B (or near-full with 16B header) must succeed
        big, _ = alloc.alloc(60000)
        assert big is not None


def test_slab_reclaims_empty_pages_on_sawtooth():
    alloc = SlabAllocator(capacity=1 << 20)
    temps = [alloc.alloc(1500)[0] for _ in range(200)]
    for a in temps:
        alloc.free(a)
    assert len(alloc.page_live_counts) == 0
    big, _ = alloc.alloc(4096)
    assert big is not None
