#!/usr/bin/env python3
"""
P16: Interval Heap Double-Ended Priority Queue (van Leeuwen & Wood 1993)
Batch: 20270101-gem-85h0 (gem85h0)
Supports O(1) peek_min/peek_max and O(log n) push/pop_min/pop_max.
"""
import argparse
import random
import time


class IntervalHeap:
    """Complete binary tree where each node stores [low, high] with parent interval enclosing child intervals."""
    def __init__(self):
        self._nodes = []  # list of [lo, hi] pairs; last node may have len == 1
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def peek_min(self):
        if not self._size:
            raise IndexError("peek_min from empty IntervalHeap")
        return self._nodes[0][0]

    def peek_max(self):
        if not self._size:
            raise IndexError("peek_max from empty IntervalHeap")
        root = self._nodes[0]
        return root[1] if len(root) == 2 else root[0]

    def push(self, val):
        self._size += 1
        if not self._nodes or len(self._nodes[-1]) == 2:
            self._nodes.append([val])
            idx = len(self._nodes) - 1
            if idx == 0:
                return
            p = (idx - 1) // 2
            if val < self._nodes[p][0]:
                self._sift_up_min(idx, is_single=True)
            elif val > self._nodes[p][1]:
                self._sift_up_max(idx, is_single=True)
        else:
            last = self._nodes[-1]
            if val < last[0]:
                last.insert(0, val)
                self._sift_up_min(len(self._nodes) - 1, is_single=False)
            else:
                last.append(val)
                self._sift_up_max(len(self._nodes) - 1, is_single=False)

    def _sift_up_min(self, idx: int, is_single: bool = False):
        while idx > 0:
            p = (idx - 1) // 2
            if self._nodes[idx][0] < self._nodes[p][0]:
                self._nodes[idx][0], self._nodes[p][0] = self._nodes[p][0], self._nodes[idx][0]
                idx = p
            else:
                break

    def _sift_up_max(self, idx: int, is_single: bool = False):
        while idx > 0:
            p = (idx - 1) // 2
            cur_slot = 0 if (is_single and len(self._nodes[idx]) == 1) else 1
            if self._nodes[idx][cur_slot] > self._nodes[p][1]:
                self._nodes[idx][cur_slot], self._nodes[p][1] = self._nodes[p][1], self._nodes[idx][cur_slot]
                idx = p
                is_single = False
            else:
                break

    def pop_min(self):
        if not self._size:
            raise IndexError("pop_min from empty IntervalHeap")
        res = self._nodes[0][0]
        self._size -= 1
        if self._size == 0:
            self._nodes.clear()
            return res
        if len(self._nodes) == 1:
            self._nodes[0] = [self._nodes[0][1]]
            return res
        last = self._nodes[-1]
        rep = last.pop(0)
        if not last:
            self._nodes.pop()
        self._nodes[0][0] = rep
        if len(self._nodes[0]) == 2 and self._nodes[0][0] > self._nodes[0][1]:
            self._nodes[0][0], self._nodes[0][1] = self._nodes[0][1], self._nodes[0][0]
        self._sift_down_min(0)
        return res

    def pop_max(self):
        if not self._size:
            raise IndexError("pop_max from empty IntervalHeap")
        root = self._nodes[0]
        if self._size == 1:
            self._size = 0
            self._nodes.clear()
            return root[0]
        res = root[1]
        self._size -= 1
        if len(self._nodes) == 1:
            root.pop()
            return res
        last = self._nodes[-1]
        rep = last.pop()
        if not last:
            self._nodes.pop()
        self._nodes[0][1] = rep
        if self._nodes[0][0] > self._nodes[0][1]:
            self._nodes[0][0], self._nodes[0][1] = self._nodes[0][1], self._nodes[0][0]
        self._sift_down_max(0)
        return res

    def _sift_down_min(self, idx: int):
        n = len(self._nodes)
        while True:
            l = 2 * idx + 1
            r = l + 1
            smallest = idx
            if l < n and self._nodes[l][0] < self._nodes[smallest][0]:
                smallest = l
            if r < n and self._nodes[r][0] < self._nodes[smallest][0]:
                smallest = r
            if smallest == idx:
                break
            self._nodes[idx][0], self._nodes[smallest][0] = self._nodes[smallest][0], self._nodes[idx][0]
            if len(self._nodes[smallest]) == 2 and self._nodes[smallest][0] > self._nodes[smallest][1]:
                self._nodes[smallest][0], self._nodes[smallest][1] = self._nodes[smallest][1], self._nodes[smallest][0]
            idx = smallest

    def _sift_down_max(self, idx: int):
        n = len(self._nodes)
        while True:
            l = 2 * idx + 1
            r = l + 1
            largest = idx
            l_val = self._nodes[l][-1] if l < n else None
            r_val = self._nodes[r][-1] if r < n else None
            cur_val = self._nodes[largest][-1]
            if l_val is not None and l_val > cur_val:
                largest = l
                cur_val = l_val
            if r_val is not None and r_val > cur_val:
                largest = r
            if largest == idx:
                break
            slot = len(self._nodes[largest]) - 1
            self._nodes[idx][1], self._nodes[largest][slot] = self._nodes[largest][slot], self._nodes[idx][1]
            if len(self._nodes[largest]) == 2 and self._nodes[largest][0] > self._nodes[largest][1]:
                self._nodes[largest][0], self._nodes[largest][1] = self._nodes[largest][1], self._nodes[largest][0]
            idx = largest


def self_test():
    rng = random.Random(8516)
    ih = IntervalHeap()
    ref = []
    for _ in range(3000):
        op = rng.random()
        if not ref or op < 0.55:
            x = rng.randint(-5000, 5000)
            ih.push(x)
            ref.append(x)
            ref.sort()
        elif op < 0.775:
            assert ih.peek_min() == ref[0]
            assert ih.pop_min() == ref.pop(0)
        else:
            assert ih.peek_max() == ref[-1]
            assert ih.pop_max() == ref.pop()
        assert len(ih) == len(ref)
        if ref:
            assert ih.peek_min() == ref[0] and ih.peek_max() == ref[-1]
    while ref:
        assert ih.pop_min() == ref.pop(0)
    # 10,000-op microbenchmark
    t0 = time.perf_counter()
    for i in range(5000):
        ih.push((i * 7919) % 100003)
    for _ in range(2500):
        ih.pop_min(); ih.pop_max()
    ms = (time.perf_counter() - t0) * 1000.0
    assert len(ih) == 0
    print(f"INTERVAL HEAP SELF-TEST PASS: fuzz=3000 steps, ops_10k_ms={ms:.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    self_test()
