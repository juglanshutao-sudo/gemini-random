import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from allocators import BuddyAllocator, BumpAllocator, FreeListAllocator, SlabAllocator


def test_no_overlapping_live_allocations_and_size_guards():
    for cls in (BumpAllocator, FreeListAllocator, BuddyAllocator, SlabAllocator):
        alloc = cls(capacity=65536)
        for bad_sz in (0, -16):
            try:
                alloc.alloc(bad_sz)
                raise AssertionError("Expected ValueError for size <= 0")
            except ValueError:
                pass
        ranges = []
        for sz in (32, 64, 100, 250, 512, 1024):
            addr, _ = alloc.alloc(sz)
            assert addr is not None
            ranges.append((addr, addr + sz))
        ranges.sort()
        for (_, e1), (s2, _) in zip(ranges, ranges[1:]):
            assert e1 <= s2


def test_buddy_guards_and_full_coalescing():
    for bad in (lambda: BuddyAllocator(0), lambda: BuddyAllocator(1024, min_block=48)):
        try:
            bad()
            raise AssertionError("Expected ValueError")
        except ValueError:
            pass
    for cls in (FreeListAllocator, BuddyAllocator):
        alloc = cls(capacity=65536)
        addrs = [alloc.alloc(4096)[0] for _ in range(8)]
        for a in addrs:
            alloc.free(a)
        assert alloc.alloc(60000)[0] is not None


def test_slab_o1_reclamation_and_committed_waste_accounting():
    alloc = SlabAllocator(capacity=1 << 20)
    a, _ = alloc.alloc(1500)
    # 1500B inside 4096B committed page -> committed waste = (4096-1500)/4096 = 63.4%
    assert alloc.stats()["internal_frag"] > 0.60
    alloc.free(a)
    assert len(alloc.page_meta) == 0
    assert alloc.alloc(4096)[0] is not None
