#!/usr/bin/env python3
"""
P16: Okasaki Banker's Queue — Purely Functional Persistent FIFO Queue Engine
Batch: 20270101-gem-77z2 (gem77z2)
Maintains structural invariant len_f >= len_r with persistent immutable cons-lists.
"""
import random
import time


class _Cons:
    __slots__ = ("head", "tail")
    def __init__(self, head, tail):
        self.head = head
        self.tail = tail


def _to_list(node):
    out = []
    while node is not None:
        out.append(node.head)
        node = node.tail
    return out


def _append_rev(front, rear):
    """Purely functional front ++ reverse(rear) returning a new persistent _Cons chain."""
    acc = None
    cur = rear
    while cur is not None:
        acc = _Cons(cur.head, acc)
        cur = cur.tail
    f_items = _to_list(front)
    for x in reversed(f_items):
        acc = _Cons(x, acc)
    return acc


class BankersQueue:
    """Immutable, persistent FIFO queue enforcing |front| >= |rear|."""
    __slots__ = ("_len_f", "_front", "_len_r", "_rear")

    def __init__(self, len_f=0, front=None, len_r=0, rear=None):
        self._len_f = len_f
        self._front = front
        self._len_r = len_r
        self._rear = rear

    @classmethod
    def _check(cls, len_f, front, len_r, rear):
        if len_r <= len_f:
            return cls(len_f, front, len_r, rear)
        return cls(len_f + len_r, _append_rev(front, rear), 0, None)

    def __len__(self):
        return self._len_f + self._len_r

    def is_empty(self):
        return self._len_f == 0

    def snoc(self, x):
        """Return a new queue with x appended at the rear (does not mutate self)."""
        return self._check(self._len_f, self._front, self._len_r + 1, _Cons(x, self._rear))

    def head(self):
        if self._front is None:
            raise IndexError("head from empty BankersQueue")
        return self._front.head

    def tail(self):
        """Return a new queue with the front element removed (does not mutate self)."""
        if self._front is None:
            raise IndexError("tail from empty BankersQueue")
        return self._check(self._len_f - 1, self._front.tail, self._len_r, self._rear)

    def to_list(self):
        return _to_list(self._front) + list(reversed(_to_list(self._rear)))


def self_test():
    rng = random.Random(7716)
    # Track multiple historical versions to verify true structural persistence
    versions_q = [BankersQueue()]
    versions_ref = [[]]
    for step in range(3000):
        idx = rng.randrange(len(versions_q))
        q, ref = versions_q[idx], versions_ref[idx]
        assert len(q) == len(ref)
        if not ref or rng.random() < 0.62:
            val = rng.randrange(100000)
            nq = q.snoc(val)
            nref = ref + [val]
        else:
            assert q.head() == ref[0]
            nq = q.tail()
            nref = ref[1:]
        assert nq._len_f >= nq._len_r, "Banker's invariant |front| >= |rear| violated"
        if step % 20 == 0:
            assert nq.to_list() == nref
        # Keep up to 64 live persistent snapshots
        if len(versions_q) < 64:
            versions_q.append(nq); versions_ref.append(nref)
        else:
            slot = rng.randrange(len(versions_q))
            versions_q[slot] = nq; versions_ref[slot] = nref
    # Verify all 64 surviving snapshots match reference lists
    for q, ref in zip(versions_q, versions_ref):
        assert q.to_list() == ref

    # 10,000-op benchmark
    t0 = time.perf_counter()
    q = BankersQueue()
    for i in range(5000):
        q = q.snoc(i)
    for i in range(5000):
        assert q.head() == i
        q = q.tail()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert q.is_empty()
    print(f"BANKERS QUEUE SELF-TEST PASS: fuzz=3000 persistent_snapshots=64 bench_10k_ops_ms={elapsed_ms:.2f}")

if __name__ == "__main__":
    self_test()
