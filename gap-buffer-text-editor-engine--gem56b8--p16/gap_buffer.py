#!/usr/bin/env python3
"""
P16: Gap Buffer Text-Editor Core Engine
Batch: 20261231-gem-56b8 (gem56b8)
"""
import random
import time


class GapBuffer:
    """Emacs-style dynamic Gap Buffer with amortized O(1) cursor-local edits."""

    def __init__(self, initial_text: str = "", initial_gap: int = 32):
        gap = max(8, initial_gap)
        n = len(initial_text)
        self._buf = list(initial_text) + [""] * gap
        self._gap_start = n
        self._gap_end = n + gap

    def __len__(self) -> int:
        return len(self._buf) - (self._gap_end - self._gap_start)

    @property
    def cursor(self) -> int:
        return self._gap_start

    @property
    def gap_size(self) -> int:
        return self._gap_end - self._gap_start

    def _grow(self, min_needed: int):
        old_cap = len(self._buf)
        new_gap = max(old_cap, min_needed * 2, 32)
        prefix = self._buf[:self._gap_start]
        suffix = self._buf[self._gap_end:]
        self._buf = prefix + [""] * new_gap + suffix
        self._gap_end = self._gap_start + new_gap

    def move_cursor(self, pos: int):
        pos = max(0, min(len(self), pos))
        if pos < self._gap_start:
            shift = self._gap_start - pos
            self._buf[self._gap_end - shift:self._gap_end] = self._buf[pos:self._gap_start]
            self._gap_start -= shift
            self._gap_end -= shift
        elif pos > self._gap_start:
            shift = pos - self._gap_start
            self._buf[self._gap_start:self._gap_start + shift] = self._buf[self._gap_end:self._gap_end + shift]
            self._gap_start += shift
            self._gap_end += shift

    def insert(self, text: str):
        if not text:
            return
        m = len(text)
        if self.gap_size < m:
            self._grow(m)
        self._buf[self._gap_start:self._gap_start + m] = list(text)
        self._gap_start += m

    def backspace(self, count: int = 1) -> str:
        k = max(0, min(count, self._gap_start))
        if k == 0:
            return ""
        removed = "".join(self._buf[self._gap_start - k:self._gap_start])
        self._gap_start -= k
        return removed

    def delete_forward(self, count: int = 1) -> str:
        avail = len(self._buf) - self._gap_end
        k = max(0, min(count, avail))
        if k == 0:
            return ""
        removed = "".join(self._buf[self._gap_end:self._gap_end + k])
        self._gap_end += k
        return removed

    def text(self) -> str:
        return "".join(self._buf[:self._gap_start]) + "".join(self._buf[self._gap_end:])


def self_test():
    rng = random.Random(5616)
    gb = GapBuffer("hello world", initial_gap=8)
    ref = "hello world"
    cur = len(ref)
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789 \n"

    for _ in range(3000):
        op = rng.choices(["insert", "move", "bksp", "del"], weights=[40, 25, 20, 15])[0]
        if op == "insert":
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 5)))
            gb.insert(s)
            ref = ref[:cur] + s + ref[cur:]
            cur += len(s)
        elif op == "move":
            npos = rng.randint(0, len(ref))
            gb.move_cursor(npos)
            cur = npos
        elif op == "bksp":
            k = rng.randint(1, 4)
            rem = gb.backspace(k)
            act = min(k, cur)
            assert rem == ref[cur - act:cur]
            ref = ref[:cur - act] + ref[cur:]
            cur -= act
        else:
            k = rng.randint(1, 4)
            rem = gb.delete_forward(k)
            act = min(k, len(ref) - cur)
            assert rem == ref[cur:cur + act]
            ref = ref[:cur] + ref[cur + act:]
        assert gb.cursor == cur and len(gb) == len(ref)
    assert gb.text() == ref

    # Microbenchmark: 10,000 local edits in middle of 20,000-char doc
    doc = "x" * 20000
    t0 = time.perf_counter()
    gb2 = GapBuffer(doc)
    gb2.move_cursor(10000)
    for i in range(10000):
        gb2.insert("a")
        if i % 3 == 0:
            gb2.backspace(1)
    t_local_ms = (time.perf_counter() - t0) * 1000.0
    assert len(gb2) == 20000 + 10000 - 3334
    print(f"GAP BUFFER SELF-TEST PASS: fuzz=3000 steps, final_len={len(ref)}, local_10k_edits_ms={t_local_ms:.2f}")


if __name__ == "__main__":
    self_test()
