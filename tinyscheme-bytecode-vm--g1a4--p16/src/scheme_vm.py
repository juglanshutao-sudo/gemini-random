#!/usr/bin/env python3
"""TinyScheme Bytecode VM — Lexical-Scoped Scheme Compiler, Stack Bytecode VM,
Closures, True Tail-Call Optimization (100k+ mutual tail recursion in constant stack),
Explicit-Worklist Mark-and-Sweep GC (with stress-GC mode), and Bytecode Disassembler.
Addresses pitfalls from Crafting Interpreters (clox), mal, and chibi-scheme.
"""
from __future__ import annotations
import argparse, json, sys
from dataclasses import dataclass, field

# ---------- Lexer & Parser ----------
class Symbol(str):
    pass

def tokenize(src: str) -> list[str]:
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c.isspace():
            i += 1
        elif c == ";":
            while i < n and src[i] != "\n": i += 1
        elif c in "()'":
            out.append(c); i += 1
        elif c == '"':
            j = i + 1; buf = []
            while j < n and src[j] != '"':
                if src[j] == "\\" and j + 1 < n:
                    j += 1; buf.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(src[j], src[j]))
                else:
                    buf.append(src[j])
                j += 1
            out.append('"' + "".join(buf) + '"'); i = j + 1
        else:
            j = i
            while j < n and not src[j].isspace() and src[j] not in "();": j += 1
            out.append(src[i:j]); i = j
    return out

def parse_all(src: str) -> list:
    toks = tokenize(src)
    pos = 0
    def parse_one():
        nonlocal pos
        tok = toks[pos]; pos += 1
        if tok == "(":
            lst = []
            while toks[pos] != ")":
                lst.append(parse_one())
            pos += 1
            return lst
        if tok == "'":
            return [Symbol("quote"), parse_one()]
        if tok == "#t": return True
        if tok == "#f": return False
        if tok.startswith('"'): return tok[1:-1]
        try: return int(tok)
        except ValueError:
            try: return float(tok)
            except ValueError: return Symbol(tok)
    exprs = []
    while pos < len(toks):
        exprs.append(parse_one())
    return exprs

# ---------- GC-Managed Heap Objects ----------
class GCObject:
    marked: bool = False

class Pair(GCObject):
    def __init__(self, car, cdr):
        self.car = car; self.cdr = cdr; self.marked = False
    def __repr__(self):
        items = []
        cur = self
        while isinstance(cur, Pair):
            items.append(repr(cur.car)); cur = cur.cdr
        if cur is None: return "(" + " ".join(items) + ")"
        return "(" + " ".join(items) + " . " + repr(cur) + ")"

class EnvFrame(GCObject):
    def __init__(self, bindings: dict[str, object], parent: EnvFrame | None):
        self.bindings = bindings; self.parent = parent; self.marked = False

@dataclass
class CodeObj:
    name: str
    params: list[str]
    code: list[tuple]
    consts: list

class Closure(GCObject):
    def __init__(self, code_obj: CodeObj, env: EnvFrame | None):
        self.code_obj = code_obj; self.env = env; self.marked = False

# ---------- Bytecode Compiler with Tail-Position Tracking ----------
def compile_expr(expr, code: list, consts: list, tail: bool = False):
    if not isinstance(expr, list):
        if isinstance(expr, Symbol):
            code.append(("LOAD_VAR", str(expr)))
        else:
            idx = len(consts); consts.append(expr)
            code.append(("CONST", idx))
        return
    if not expr:
        idx = len(consts); consts.append(None)
        code.append(("CONST", idx)); return

    head = expr[0]
    if isinstance(head, Symbol):
        if head == "quote":
            idx = len(consts); consts.append(expr[1])
            code.append(("CONST", idx)); return
        if head == "define":
            if isinstance(expr[1], list):
                name = str(expr[1][0])
                lam = [Symbol("lambda"), expr[1][1:], *expr[2:]]
                compile_expr(lam, code, consts, tail=False)
                code.append(("DEFINE", name)); return
            compile_expr(expr[2], code, consts, tail=False)
            code.append(("DEFINE", str(expr[1]))); return
        if head == "set!":
            compile_expr(expr[2], code, consts, tail=False)
            code.append(("SET_VAR", str(expr[1]))); return
        if head == "if":
            compile_expr(expr[1], code, consts, tail=False)
            jf_pos = len(code); code.append(("JUMP_IF_FALSE", None))
            compile_expr(expr[2], code, consts, tail=tail)
            jend_pos = len(code); code.append(("JUMP", None))
            code[jf_pos] = ("JUMP_IF_FALSE", len(code))
            if len(expr) > 3:
                compile_expr(expr[3], code, consts, tail=tail)
            else:
                idx = len(consts); consts.append(None); code.append(("CONST", idx))
            code[jend_pos] = ("JUMP", len(code)); return
        if head == "begin":
            for i, sub in enumerate(expr[1:]):
                is_last = (i == len(expr) - 2)
                compile_expr(sub, code, consts, tail=(tail and is_last))
                if not is_last: code.append(("POP",))
            return
        if head == "lambda":
            params = [str(p) for p in expr[1]]
            sub_code, sub_consts = [], []
            body = expr[2:]
            for i, sub in enumerate(body):
                is_last = (i == len(body) - 1)
                compile_expr(sub, sub_code, sub_consts, tail=is_last)
                if not is_last: sub_code.append(("POP",))
            sub_code.append(("RETURN",))
            cobj = CodeObj("<lambda>", params, sub_code, sub_consts)
            idx = len(consts); consts.append(cobj)
            code.append(("MAKE_CLOSURE", idx)); return

    # Function application
    compile_expr(head, code, consts, tail=False)
    for arg in expr[1:]:
        compile_expr(arg, code, consts, tail=False)
    code.append(("TAIL_CALL" if tail else "CALL", len(expr) - 1))

def compile_program(src: str) -> CodeObj:
    exprs = parse_all(src)
    code, consts = [], []
    for i, e in enumerate(exprs):
        is_last = (i == len(exprs) - 1)
        compile_expr(e, code, consts, tail=False)
        if not is_last: code.append(("POP",))
    code.append(("RETURN",))
    return CodeObj("<main>", [], code, consts)

def disassemble(cobj: CodeObj) -> str:
    lines = [f"== {cobj.name} ({', '.join(cobj.params)}) =="]
    for ip, ins in enumerate(cobj.code):
        lines.append(f"  {ip:04d}  {ins[0]:14s} {ins[1:] if len(ins) > 1 else ''}")
    return "\n".join(lines)

# ---------- Stack VM + Explicit-Worklist Mark-and-Sweep GC ----------
class SchemeVM:
    def __init__(self, stress_gc: bool = False):
        self.stress_gc = stress_gc
        self.heap: list[GCObject] = []
        self.gc_runs = 0
        self.gc_threshold = 2000
        self.gc_freed = 0
        self.stack: list = []
        self.frames: list[list] = []  # [code_obj, ip, env]
        self.max_frame_depth = 0
        self.global_env = None
        self.global_env = self._alloc(EnvFrame(self._builtins(), None))

    def _builtins(self):
        return {
            "+": lambda *a: sum(a),
            "-": lambda a, *r: -a if not r else a - sum(r),
            "*": lambda *a: (v := 1, [v := v * x for x in a], v)[-1],
            "/": lambda a, b: a / b,
            "=": lambda a, b: a == b,
            "<": lambda a, b: a < b,
            ">": lambda a, b: a > b,
            "<=": lambda a, b: a <= b,
            "not": lambda a: (a is False),
            "cons": lambda a, b: self._alloc(Pair(a, b)),
            "car": lambda p: p.car,
            "cdr": lambda p: p.cdr,
            "null?": lambda x: x is None,
            "pair?": lambda x: isinstance(x, Pair),
            "list": lambda *a: self._make_list(a),
        }

    def _make_list(self, items):
        cur = None
        for x in reversed(items):
            cur = self._alloc(Pair(x, cur))
        return cur

    def _alloc(self, obj: GCObject):
        if self.stress_gc or len(self.heap) >= self.gc_threshold:
            self.collect_garbage(extra_roots=(obj,))
        self.heap.append(obj)
        return obj

    def collect_garbage(self, extra_roots=()):
        """Explicit gray worklist mark-and-sweep (never hits Python recursion limit)."""
        worklist = []
        def mark(v):
            if isinstance(v, GCObject) and not v.marked:
                v.marked = True
                worklist.append(v)
        mark(self.global_env)
        for v in self.stack: mark(v)
        for fr in self.frames: mark(fr[2])
        for v in extra_roots: mark(v)

        while worklist:
            obj = worklist.pop()
            if isinstance(obj, Pair):
                mark(obj.car); mark(obj.cdr)
            elif isinstance(obj, Closure):
                mark(obj.env)
            elif isinstance(obj, EnvFrame):
                mark(obj.parent)
                for val in obj.bindings.values():
                    mark(val)

        alive = []
        freed = 0
        for obj in self.heap:
            if obj.marked:
                obj.marked = False
                alive.append(obj)
            else:
                freed += 1
        self.heap = alive
        self.gc_threshold = max(2000, len(alive) * 2)
        self.gc_runs += 1
        self.gc_freed += freed

    def _lookup(self, env: EnvFrame, name: str):
        cur = env
        while cur is not None:
            if name in cur.bindings:
                return cur.bindings[name]
            cur = cur.parent
        raise NameError(f"Unbound symbol: {name}")

    def _set_var(self, env: EnvFrame, name: str, val):
        cur = env
        while cur is not None:
            if name in cur.bindings:
                cur.bindings[name] = val; return
            cur = cur.parent
        raise NameError(f"Unbound symbol in set!: {name}")

    def run(self, src: str):
        main_code = compile_program(src)
        self.frames = [[main_code, 0, self.global_env]]
        self.max_frame_depth = 1
        while self.frames:
            fr = self.frames[-1]
            cobj, ip, env = fr[0], fr[1], fr[2]
            ins = cobj.code[ip]
            fr[1] = ip + 1
            op = ins[0]
            if op == "CONST":
                self.stack.append(cobj.consts[ins[1]])
            elif op == "LOAD_VAR":
                self.stack.append(self._lookup(env, ins[1]))
            elif op == "DEFINE":
                val = self.stack[-1]
                env.bindings[ins[1]] = val
            elif op == "SET_VAR":
                val = self.stack[-1]
                self._set_var(env, ins[1], val)
            elif op == "POP":
                self.stack.pop()
            elif op == "JUMP":
                fr[1] = ins[1]
            elif op == "JUMP_IF_FALSE":
                if self.stack.pop() is False:
                    fr[1] = ins[1]
            elif op == "MAKE_CLOSURE":
                self.stack.append(self._alloc(Closure(cobj.consts[ins[1]], env)))
            elif op in ("CALL", "TAIL_CALL"):
                nargs = ins[1]
                args = [self.stack.pop() for _ in range(nargs)][::-1]
                fn = self.stack.pop()
                if callable(fn):
                    res = fn(*args)
                    self.stack.append(res)
                elif isinstance(fn, Closure):
                    bindings = dict(zip(fn.code_obj.params, args))
                    new_env = self._alloc(EnvFrame(bindings, fn.env))
                    if op == "TAIL_CALL":
                        # Reuse current frame in-place -> O(1) stack!
                        fr[0] = fn.code_obj; fr[1] = 0; fr[2] = new_env
                    else:
                        self.frames.append([fn.code_obj, 0, new_env])
                        if len(self.frames) > self.max_frame_depth:
                            self.max_frame_depth = len(self.frames)
                else:
                    raise TypeError(f"Not callable: {fn}")
            elif op == "RETURN":
                self.frames.pop()
        return self.stack.pop() if self.stack else None


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("-e", "--eval", default="(begin (define (sum-tail n acc) (if (= n 0) acc (sum-tail (- n 1) (+ acc n)))) (sum-tail 10000 0))")
    p.add_argument("--disasm", action="store_true")
    p.add_argument("--stress-gc", action="store_true")
    args = p.parse_args()
    if args.disasm:
        print(disassemble(compile_program(args.eval)))
    vm = SchemeVM(stress_gc=args.stress_gc)
    res = vm.run(args.eval)
    print(json.dumps({"result": res, "max_frame_depth": vm.max_frame_depth, "gc_runs": vm.gc_runs, "gc_freed": vm.gc_freed}))
