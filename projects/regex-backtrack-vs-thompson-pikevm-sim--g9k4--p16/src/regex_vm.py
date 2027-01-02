"""Regex bytecode VM comparing Backtracking vs iterative Thompson NFA vs iterative PikeVM (V2)."""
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
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("n must be a positive integer")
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
    if not prog:
        raise ValueError("Empty bytecode program")
    steps = 0
    n_text = len(text)
    stack: list[tuple[int, int]] = [(0, 0)]
    eps_visited: set[tuple[int, int]] = set()
    while stack:
        pc, sp = stack.pop()
        if steps >= max_steps:
            return {"matched": None, "steps": steps, "aborted_redos": True}
        steps += 1
        inst = prog[pc]
        if inst.op == "CHAR":
            if sp < n_text and text[sp] == inst.ch:
                stack.append((pc + 1, sp + 1))
        elif inst.op == "ANY":
            if sp < n_text:
                stack.append((pc + 1, sp + 1))
        elif inst.op == "JMP":
            if (pc, sp) not in eps_visited:
                eps_visited.add((pc, sp))
                stack.append((inst.x, sp))
        elif inst.op == "SPLIT":
            stack.append((inst.y, sp))
            stack.append((inst.x, sp))
        elif inst.op == "SAVE":
            stack.append((pc + 1, sp))
        elif inst.op == "MATCH":
            if sp == n_text:
                return {"matched": True, "steps": steps, "aborted_redos": False}
    return {"matched": False, "steps": steps, "aborted_redos": False}


def run_thompson(prog: list[Inst], text: str) -> dict:
    if not prog:
        raise ValueError("Empty bytecode program")
    steps = 0
    def add_thread(tlist: list[int], seen: set[int], start_pc: int):
        nonlocal steps
        work = [start_pc]
        while work:
            pc = work.pop()
            if pc in seen:
                continue
            seen.add(pc)
            steps += 1
            inst = prog[pc]
            if inst.op == "JMP":
                work.append(inst.x)
            elif inst.op == "SPLIT":
                work.append(inst.y); work.append(inst.x)
            elif inst.op == "SAVE":
                work.append(pc + 1)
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
    return {"matched": any(prog[pc].op == "MATCH" for pc in clist), "steps": steps}


def run_pikevm(prog: list[Inst], text: str, n_saves: int = 2) -> dict:
    if not prog:
        raise ValueError("Empty bytecode program")
    steps = 0
    def add_thread(tlist: list[tuple[int, tuple[int, ...]]], seen: set[int], start_pc: int, sp: int, init_saved: tuple[int, ...]):
        nonlocal steps
        work = [(start_pc, init_saved)]
        while work:
            pc, saved = work.pop()
            if pc in seen:
                continue
            seen.add(pc)
            steps += 1
            inst = prog[pc]
            if inst.op == "JMP":
                work.append((inst.x, saved))
            elif inst.op == "SPLIT":
                work.append((inst.y, saved)); work.append((inst.x, saved))
            elif inst.op == "SAVE":
                if not (0 <= inst.x < n_saves):
                    raise ValueError(f"SAVE slot {inst.x} out of range [0, {n_saves})")
                ns = list(saved); ns[inst.x] = sp
                work.append((pc + 1, tuple(ns)))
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
        rows.append({"n": n, "backtrack": run_backtrack(prog, s, 50000), "thompson": run_thompson(prog, s), "pikevm": run_pikevm(prog, s)})
    return rows


if __name__ == "__main__":
    out_dir = pathlib.Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_benchmark()
    (out_dir / "regex_vm_metrics.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    for r in res:
        print(f"n={r['n']:2d} BT={r['backtrack']['steps']:6d} (aborted={r['backtrack']['aborted_redos']}) Thompson={r['thompson']['steps']:5d} PikeVM={r['pikevm']['steps']:5d}")
