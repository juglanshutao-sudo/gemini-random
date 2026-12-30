"""Regex bytecode VM comparing Recursive Backtracking vs Thompson NFA vs PikeVM (submatch capture)."""
from __future__ import annotations
import json, pathlib
from dataclasses import dataclass


@dataclass
class Inst:
    op: str  # CHAR, ANY, SPLIT, JMP, SAVE, MATCH
    ch: str = ""
    x: int = 0
    y: int = 0


def compile_pathological_an(n: int) -> list[Inst]:
    """Compile (a?){n}a{n} with outer capture group 0 -> classic Russ Cox benchmark."""
    if n < 1:
        raise ValueError("n must be >= 1")
    prog: list[Inst] = [Inst("SAVE", x=0)]
    for _ in range(n):
        idx = len(prog)
        prog.append(Inst("SPLIT", x=idx + 1, y=idx + 2))
        prog.append(Inst("CHAR", ch="a"))
    for _ in range(n):
        prog.append(Inst("CHAR", ch="a"))
    prog.append(Inst("SAVE", x=1))
    prog.append(Inst("MATCH"))
    return prog


def run_backtrack(prog: list[Inst], text: str, max_steps: int = 50000) -> dict:
    steps = 0
    n_text = len(text)
    stack: list[tuple[int, int]] = [(0, 0)]
    while stack:
        pc, sp = stack.pop()
        steps += 1
        if steps > max_steps:
            return {"matched": None, "steps": steps, "aborted_redos": True}
        inst = prog[pc]
        if inst.op == "CHAR":
            if sp < n_text and text[sp] == inst.ch:
                stack.append((pc + 1, sp + 1))
        elif inst.op == "ANY":
            if sp < n_text:
                stack.append((pc + 1, sp + 1))
        elif inst.op == "JMP":
            stack.append((inst.x, sp))
        elif inst.op == "SPLIT":
            # Push y first so x is explored first (leftmost-first)
            stack.append((inst.y, sp))
            stack.append((inst.x, sp))
        elif inst.op == "SAVE":
            stack.append((pc + 1, sp))
        elif inst.op == "MATCH":
            if sp == n_text:
                return {"matched": True, "steps": steps, "aborted_redos": False}
    return {"matched": False, "steps": steps, "aborted_redos": False}


def run_thompson(prog: list[Inst], text: str) -> dict:
    steps = 0
    def add_thread(tlist: list[int], seen: set[int], pc: int):
        nonlocal steps
        if pc in seen:
            return
        seen.add(pc)
        steps += 1
        inst = prog[pc]
        if inst.op == "JMP":
            add_thread(tlist, seen, inst.x)
        elif inst.op == "SPLIT":
            add_thread(tlist, seen, inst.x)
            add_thread(tlist, seen, inst.y)
        elif inst.op == "SAVE":
            add_thread(tlist, seen, pc + 1)
        else:
            tlist.append(pc)

    clist: list[int] = []
    add_thread(clist, set(), 0)
    for ch in text:
        nlist: list[int] = []
        nseen: set[int] = set()
        for pc in clist:
            steps += 1
            inst = prog[pc]
            if (inst.op == "CHAR" and inst.ch == ch) or inst.op == "ANY":
                add_thread(nlist, nseen, pc + 1)
        clist = nlist
    matched = any(prog[pc].op == "MATCH" for pc in clist)
    return {"matched": matched, "steps": steps}


def run_pikevm(prog: list[Inst], text: str, n_saves: int = 2) -> dict:
    """PikeVM with leftmost-first submatch capture slots."""
    steps = 0
    def add_thread(tlist: list[tuple[int, tuple[int, ...]]], seen: set[int], pc: int, sp: int, saved: tuple[int, ...]):
        nonlocal steps
        if pc in seen:
            return
        seen.add(pc)
        steps += 1
        inst = prog[pc]
        if inst.op == "JMP":
            add_thread(tlist, seen, inst.x, sp, saved)
        elif inst.op == "SPLIT":
            add_thread(tlist, seen, inst.x, sp, saved)
            add_thread(tlist, seen, inst.y, sp, saved)
        elif inst.op == "SAVE":
            ns = list(saved)
            ns[inst.x] = sp
            add_thread(tlist, seen, pc + 1, sp, tuple(ns))
        else:
            tlist.append((pc, saved))

    clist: list[tuple[int, tuple[int, ...]]] = []
    add_thread(clist, set(), 0, 0, tuple([-1] * n_saves))
    for sp, ch in enumerate(text):
        nlist: list[tuple[int, tuple[int, ...]]] = []
        nseen: set[int] = set()
        for pc, saved in clist:
            steps += 1
            inst = prog[pc]
            if (inst.op == "CHAR" and inst.ch == ch) or inst.op == "ANY":
                add_thread(nlist, nseen, pc + 1, sp + 1, saved)
        clist = nlist
    for pc, saved in clist:
        if prog[pc].op == "MATCH":
            return {"matched": True, "steps": steps, "captures": list(saved)}
    return {"matched": False, "steps": steps, "captures": None}


def run_benchmark() -> list[dict]:
    rows = []
    for n in [6, 10, 14, 18]:
        prog = compile_pathological_an(n)
        s = "a" * n
        bt = run_backtrack(prog, s, max_steps=50000)
        th = run_thompson(prog, s)
        pk = run_pikevm(prog, s)
        rows.append({"n": n, "backtrack": bt, "thompson": th, "pikevm": pk})
    return rows


if __name__ == "__main__":
    out_dir = pathlib.Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_benchmark()
    (out_dir / "regex_vm_metrics.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    for r in res:
        print(f"n={r['n']:2d} BT={r['backtrack']['steps']:6d} (aborted={r['backtrack']['aborted_redos']}) Thompson={r['thompson']['steps']:5d} PikeVM={r['pikevm']['steps']:5d}")
