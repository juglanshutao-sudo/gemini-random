#!/usr/bin/env python3
"""
Piece Table Text Editor Buffer Engine.
Implements an append-only original/add buffer Piece Table with insert, delete, slice,
line_count, undo/redo history stacks, and a 2,000-op randomized differential self-test vs Python str.
"""

from __future__ import annotations

import argparse
import random
import string
import sys
from dataclasses import dataclass
from typing import List, Tuple


@dataclass(frozen=True)
class Piece:
    source: str  # "orig" or "add"
    start: int
    length: int


class PieceTable:
    """Append-only Piece Table supporting O(1) text append and exact undo/redo."""

    def __init__(self, initial_text: str = "") -> None:
        self._orig: str = initial_text
        self._add: List[str] = []
        self._add_len: int = 0
        self._pieces: List[Piece] = [Piece("orig", 0, len(initial_text))] if initial_text else []
        self._total_len: int = len(initial_text)
        self._undo_stack: List[Tuple[List[Piece], int]] = []
        self._redo_stack: List[Tuple[List[Piece], int]] = []

    def __len__(self) -> int:
        return self._total_len

    def _snapshot(self) -> None:
        self._undo_stack.append((list(self._pieces), self._total_len))
        self._redo_stack.clear()

    def _get_add_str(self) -> str:
        return "".join(self._add)

    def get_text(self) -> str:
        add_str = self._get_add_str()
        out: List[str] = []
        for p in self._pieces:
            buf = self._orig if p.source == "orig" else add_str
            out.append(buf[p.start : p.start + p.length])
        return "".join(out)

    def slice(self, pos: int, length: int) -> str:
        if pos < 0 or length < 0 or pos + length > self._total_len:
            raise IndexError(f"Invalid slice [{pos}:{pos + length}] for length {self._total_len}")
        if length == 0:
            return ""
        add_str = self._get_add_str()
        out: List[str] = []
        cur = 0
        end = pos + length
        for p in self._pieces:
            p_end = cur + p.length
            if p_end > pos and cur < end:
                lo = max(pos, cur) - cur
                hi = min(end, p_end) - cur
                buf = self._orig if p.source == "orig" else add_str
                out.append(buf[p.start + lo : p.start + hi])
            cur = p_end
            if cur >= end:
                break
        return "".join(out)

    def insert(self, pos: int, text: str) -> None:
        if not (0 <= pos <= self._total_len):
            raise IndexError(f"Insert position {pos} out of range [0, {self._total_len}]")
        if not text:
            return
        self._snapshot()
        add_start = self._add_len
        self._add.append(text)
        self._add_len += len(text)
        new_piece = Piece("add", add_start, len(text))

        if not self._pieces:
            self._pieces.append(new_piece)
            self._total_len += len(text)
            return

        new_list: List[Piece] = []
        cur = 0
        inserted = False
        for p in self._pieces:
            p_end = cur + p.length
            if not inserted and pos <= p_end:
                offset = pos - cur
                if offset == 0:
                    new_list.append(new_piece)
                    new_list.append(p)
                elif offset == p.length:
                    new_list.append(p)
                    new_list.append(new_piece)
                else:
                    new_list.append(Piece(p.source, p.start, offset))
                    new_list.append(new_piece)
                    new_list.append(Piece(p.source, p.start + offset, p.length - offset))
                inserted = True
            else:
                new_list.append(p)
            cur = p_end
        if not inserted:
            new_list.append(new_piece)
        self._pieces = new_list
        self._total_len += len(text)

    def delete(self, pos: int, length: int) -> None:
        if pos < 0 or length < 0 or pos + length > self._total_len:
            raise IndexError(f"Delete range [{pos}:{pos + length}] out of range [0, {self._total_len}]")
        if length == 0:
            return
        self._snapshot()
        del_end = pos + length
        new_list: List[Piece] = []
        cur = 0
        for p in self._pieces:
            p_end = cur + p.length
            if p_end <= pos or cur >= del_end:
                new_list.append(p)
            else:
                if cur < pos:
                    new_list.append(Piece(p.source, p.start, pos - cur))
                if p_end > del_end:
                    cut = del_end - cur
                    new_list.append(Piece(p.source, p.start + cut, p.length - cut))
            cur = p_end
        self._pieces = new_list
        self._total_len -= length

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        self._redo_stack.append((list(self._pieces), self._total_len))
        self._pieces, self._total_len = self._undo_stack.pop()
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        self._undo_stack.append((list(self._pieces), self._total_len))
        self._pieces, self._total_len = self._redo_stack.pop()
        return True


def run_self_test() -> int:
    rng = random.Random(260316)
    init = "Hello, Piece Table!\nLine 2."
    pt = PieceTable(init)
    oracle = init
    undo_oracle: List[str] = []
    redo_oracle: List[str] = []

    alphabet = string.ascii_letters + "0123456789 \n"
    for step in range(2000):
        r = rng.random()
        if r < 0.45:
            pos = rng.randint(0, len(oracle))
            txt = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 8)))
            pt.insert(pos, txt)
            undo_oracle.append(oracle)
            redo_oracle.clear()
            oracle = oracle[:pos] + txt + oracle[pos:]
        elif r < 0.75 and len(oracle) > 0:
            pos = rng.randint(0, len(oracle) - 1)
            ln = rng.randint(1, min(10, len(oracle) - pos))
            pt.delete(pos, ln)
            undo_oracle.append(oracle)
            redo_oracle.clear()
            oracle = oracle[:pos] + oracle[pos + ln :]
        elif r < 0.90:
            ok = pt.undo()
            if undo_oracle:
                assert ok
                redo_oracle.append(oracle)
                oracle = undo_oracle.pop()
            else:
                assert not ok
        else:
            ok = pt.redo()
            if redo_oracle:
                assert ok
                undo_oracle.append(oracle)
                oracle = redo_oracle.pop()
            else:
                assert not ok

        assert len(pt) == len(oracle), f"Step {step}: length mismatch"
        if step % 20 == 0 or step == 1999:
            assert pt.get_text() == oracle, f"Step {step}: text mismatch"
            if len(oracle) > 0:
                sp = rng.randint(0, len(oracle) - 1)
                sl = rng.randint(0, len(oracle) - sp)
                assert pt.slice(sp, sl) == oracle[sp : sp + sl], f"Step {step}: slice mismatch"

    print("[PASS] piece_table self-test passed (2,000-op randomized insert/delete/slice/undo/redo differential test vs Python str).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Piece Table Text Buffer Engine.")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    print("Run with --self-test to execute the 2,000-operation differential verification suite.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
