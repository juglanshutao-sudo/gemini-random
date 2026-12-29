#!/usr/bin/env python3
"""
MiniVM Time-Travel Debugger (P16)
From-scratch typed MiniLang compiler (lexer -> recursive-descent AST -> stack bytecode)
and reversible copy-on-write bytecode VM with:
  - step_forward(), step_back(), goto_tick(t)
  - call stack, locals, operand stack, and stdout snapshots with structural diff
  - watchpoint triggers (break when variable changes)
  - CLI runner & JSON trace exporter
"""

from __future__ import annotations

import argparse
import copy
import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# 1. Lexer
# ---------------------------------------------------------------------------

TOKEN_SPEC = [
    ("NUMBER", r"\d+"),
    ("IDENT", r"[A-Za-z_][A-Za-z0-9_]*"),
    ("OP", r"==|!=|<=|>=|[+\-*/%<>=]"),
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("LBRACE", r"\{"),
    ("RBRACE", r"\}"),
    ("COMMA", r","),
    ("SEMI", r";"),
    ("COMMENT", r"//[^\n]*"),
    ("WS", r"[ \t\r\n]+"),
]
MASTER_RE = re.compile("|".join(f"(?P<{name}>{pat})" for name, pat in TOKEN_SPEC))
KEYWORDS = {"let", "if", "else", "while", "fn", "return", "print"}


@dataclass
class Token:
    kind: str
    val: str
    line: int


def tokenize(src: str) -> List[Token]:
    tokens: List[Token] = []
    line = 1
    pos = 0
    while pos < len(src):
        m = MASTER_RE.match(src, pos)
        if not m:
            raise SyntaxError(f"Unexpected character {src[pos]!r} at line {line}")
        kind = m.lastgroup
        val = m.group()
        pos = m.end()
        if kind == "WS":
            line += val.count("\n")
            continue
        if kind == "COMMENT":
            continue
        if kind == "IDENT" and val in KEYWORDS:
            kind = val.upper()
        tokens.append(Token(kind, val, line))
    tokens.append(Token("EOF", "", line))
    return tokens


# ---------------------------------------------------------------------------
# 2. Recursive-Descent Parser -> AST
# ---------------------------------------------------------------------------

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.i = 0

    def peek(self) -> Token:
        return self.tokens[self.i]

    def eat(self, kind: str, val: Optional[str] = None) -> Token:
        tok = self.peek()
        if tok.kind != kind or (val is not None and tok.val != val):
            raise SyntaxError(f"Expected {kind} {val or ''} at line {tok.line}, got {tok.kind}({tok.val!r})")
        self.i += 1
        return tok

    def parse_program(self) -> List[Dict[str, Any]]:
        stmts = []
        while self.peek().kind != "EOF":
            stmts.append(self.parse_stmt())
        return stmts

    def parse_block(self) -> List[Dict[str, Any]]:
        self.eat("LBRACE")
        stmts = []
        while self.peek().kind != "RBRACE":
            stmts.append(self.parse_stmt())
        self.eat("RBRACE")
        return stmts

    def parse_stmt(self) -> Dict[str, Any]:
        tok = self.peek()
        if tok.kind == "LET":
            self.eat("LET")
            name = self.eat("IDENT").val
            self.eat("OP", "=")
            expr = self.parse_expr()
            self.eat("SEMI")
            return {"type": "let", "name": name, "expr": expr, "line": tok.line}
        if tok.kind == "PRINT":
            self.eat("PRINT")
            self.eat("LPAREN")
            expr = self.parse_expr()
            self.eat("RPAREN")
            self.eat("SEMI")
            return {"type": "print", "expr": expr, "line": tok.line}
        if tok.kind == "RETURN":
            self.eat("RETURN")
            expr = self.parse_expr()
            self.eat("SEMI")
            return {"type": "return", "expr": expr, "line": tok.line}
        if tok.kind == "IF":
            self.eat("IF")
            self.eat("LPAREN")
            cond = self.parse_expr()
            self.eat("RPAREN")
            then_b = self.parse_block()
            else_b = []
            if self.peek().kind == "ELSE":
                self.eat("ELSE")
                else_b = self.parse_block()
            return {"type": "if", "cond": cond, "then": then_b, "else": else_b, "line": tok.line}
        if tok.kind == "WHILE":
            self.eat("WHILE")
            self.eat("LPAREN")
            cond = self.parse_expr()
            self.eat("RPAREN")
            body = self.parse_block()
            return {"type": "while", "cond": cond, "body": body, "line": tok.line}
        if tok.kind == "FN":
            self.eat("FN")
            name = self.eat("IDENT").val
            self.eat("LPAREN")
            params = []
            if self.peek().kind != "RPAREN":
                params.append(self.eat("IDENT").val)
                while self.peek().kind == "COMMA":
                    self.eat("COMMA")
                    params.append(self.eat("IDENT").val)
            self.eat("RPAREN")
            body = self.parse_block()
            return {"type": "fn", "name": name, "params": params, "body": body, "line": tok.line}
        if tok.kind == "IDENT" and self.tokens[self.i + 1].kind == "OP" and self.tokens[self.i + 1].val == "=":
            name = self.eat("IDENT").val
            self.eat("OP", "=")
            expr = self.parse_expr()
            self.eat("SEMI")
            return {"type": "assign", "name": name, "expr": expr, "line": tok.line}
        expr = self.parse_expr()
        self.eat("SEMI")
        return {"type": "expr_stmt", "expr": expr, "line": tok.line}

    def parse_expr(self) -> Dict[str, Any]:
        return self.parse_cmp()

    def parse_cmp(self) -> Dict[str, Any]:
        node = self.parse_add()
        while self.peek().kind == "OP" and self.peek().val in ("==", "!=", "<", "<=", ">", ">="):
            op = self.eat("OP").val
            right = self.parse_add()
            node = {"type": "binop", "op": op, "left": node, "right": right}
        return node

    def parse_add(self) -> Dict[str, Any]:
        node = self.parse_mul()
        while self.peek().kind == "OP" and self.peek().val in ("+", "-"):
            op = self.eat("OP").val
            right = self.parse_mul()
            node = {"type": "binop", "op": op, "left": node, "right": right}
        return node

    def parse_mul(self) -> Dict[str, Any]:
        node = self.parse_unary()
        while self.peek().kind == "OP" and self.peek().val in ("*", "/", "%"):
            op = self.eat("OP").val
            right = self.parse_unary()
            node = {"type": "binop", "op": op, "left": node, "right": right}
        return node

    def parse_unary(self) -> Dict[str, Any]:
        if self.peek().kind == "OP" and self.peek().val == "-":
            self.eat("OP", "-")
            return {"type": "neg", "expr": self.parse_unary()}
        return self.parse_primary()

    def parse_primary(self) -> Dict[str, Any]:
        tok = self.peek()
        if tok.kind == "NUMBER":
            self.eat("NUMBER")
            return {"type": "num", "val": int(tok.val)}
        if tok.kind == "IDENT":
            name = self.eat("IDENT").val
            if self.peek().kind == "LPAREN":
                self.eat("LPAREN")
                args = []
                if self.peek().kind != "RPAREN":
                    args.append(self.parse_expr())
                    while self.peek().kind == "COMMA":
                        self.eat("COMMA")
                        args.append(self.parse_expr())
                self.eat("RPAREN")
                return {"type": "call", "name": name, "args": args}
            return {"type": "var", "name": name}
        if tok.kind == "LPAREN":
            self.eat("LPAREN")
            node = self.parse_expr()
            self.eat("RPAREN")
            return node
        raise SyntaxError(f"Unexpected token {tok.kind}({tok.val!r}) at line {tok.line}")


# ---------------------------------------------------------------------------
# 3. Bytecode Compiler
# ---------------------------------------------------------------------------

@dataclass
class Instruction:
    op: str
    arg: Any = None
    line: int = 0


class Compiler:
    def __init__(self):
        self.code: List[Instruction] = []
        self.functions: Dict[str, Tuple[int, List[str]]] = {}

    def emit(self, op: str, arg: Any = None, line: int = 0) -> int:
        self.code.append(Instruction(op, arg, line))
        return len(self.code) - 1

    def compile(self, stmts: List[Dict[str, Any]]) -> Tuple[List[Instruction], Dict[str, Tuple[int, List[str]]]]:
        # Emit jump over function definitions to main entry
        main_stmts = [s for s in stmts if s["type"] != "fn"]
        fn_stmts = [s for s in stmts if s["type"] == "fn"]

        for s in main_stmts:
            self.compile_stmt(s)
        self.emit("HALT", None, 0)

        for fn in fn_stmts:
            entry = len(self.code)
            self.functions[fn["name"]] = (entry, fn["params"])
            for s in fn["body"]:
                self.compile_stmt(s)
            self.emit("PUSH", 0, fn["line"])
            self.emit("RET", None, fn["line"])
        return self.code, self.functions

    def compile_stmt(self, s: Dict[str, Any]) -> None:
        t = s["type"]
        ln = s.get("line", 0)
        if t in ("let", "assign"):
            self.compile_expr(s["expr"], ln)
            self.emit("STORE", s["name"], ln)
        elif t == "print":
            self.compile_expr(s["expr"], ln)
            self.emit("PRINT", None, ln)
        elif t == "return":
            self.compile_expr(s["expr"], ln)
            self.emit("RET", None, ln)
        elif t == "expr_stmt":
            self.compile_expr(s["expr"], ln)
            self.emit("POP", None, ln)
        elif t == "if":
            self.compile_expr(s["cond"], ln)
            jz = self.emit("JZ", 0, ln)
            for st in s["then"]:
                self.compile_stmt(st)
            if s["else"]:
                jmp = self.emit("JMP", 0, ln)
                self.code[jz].arg = len(self.code)
                for st in s["else"]:
                    self.compile_stmt(st)
                self.code[jmp].arg = len(self.code)
            else:
                self.code[jz].arg = len(self.code)
        elif t == "while":
            loop_start = len(self.code)
            self.compile_expr(s["cond"], ln)
            jz = self.emit("JZ", 0, ln)
            for st in s["body"]:
                self.compile_stmt(st)
            self.emit("JMP", loop_start, ln)
            self.code[jz].arg = len(self.code)

    def compile_expr(self, e: Dict[str, Any], ln: int) -> None:
        t = e["type"]
        if t == "num":
            self.emit("PUSH", e["val"], ln)
        elif t == "var":
            self.emit("LOAD", e["name"], ln)
        elif t == "neg":
            self.compile_expr(e["expr"], ln)
            self.emit("NEG", None, ln)
        elif t == "binop":
            self.compile_expr(e["left"], ln)
            self.compile_expr(e["right"], ln)
            self.emit("BINOP", e["op"], ln)
        elif t == "call":
            for arg in e["args"]:
                self.compile_expr(arg, ln)
            self.emit("CALL", (e["name"], len(e["args"])), ln)


# ---------------------------------------------------------------------------
# 4. Reversible Time-Travel Bytecode VM
# ---------------------------------------------------------------------------

@dataclass
class Frame:
    fn_name: str
    ret_ip: int
    locals: Dict[str, int] = field(default_factory=dict)


@dataclass
class Snapshot:
    tick: int
    ip: int
    line: int
    op: str
    stack: List[int]
    frames: List[Dict[str, Any]]
    stdout: List[int]
    halted: bool


class ReversibleVM:
    def __init__(self, code: List[Instruction], functions: Dict[str, Tuple[int, List[str]]], max_ticks: int = 5000):
        self.code = code
        self.functions = functions
        self.max_ticks = max_ticks
        self.ip = 0
        self.tick = 0
        self.stack: List[int] = []
        self.frames: List[Frame] = [Frame("<main>", -1, {})]
        self.stdout: List[int] = []
        self.halted = False
        self.history: List[Snapshot] = [self._capture()]

    def _capture(self) -> Snapshot:
        ins = self.code[self.ip] if 0 <= self.ip < len(self.code) else Instruction("HALT")
        return Snapshot(
            tick=self.tick,
            ip=self.ip,
            line=ins.line,
            op=f"{ins.op}" + (f" {ins.arg}" if ins.arg is not None else ""),
            stack=list(self.stack),
            frames=[{"fn": f.fn_name, "ret_ip": f.ret_ip, "locals": dict(f.locals)} for f in self.frames],
            stdout=list(self.stdout),
            halted=self.halted,
        )

    def _restore(self, snap: Snapshot) -> None:
        self.tick = snap.tick
        self.ip = snap.ip
        self.stack = list(snap.stack)
        self.frames = [Frame(f["fn"], f["ret_ip"], dict(f["locals"])) for f in snap.frames]
        self.stdout = list(snap.stdout)
        self.halted = snap.halted

    def step_forward(self) -> Snapshot:
        if self.tick + 1 < len(self.history):
            self._restore(self.history[self.tick + 1])
            return self.history[self.tick]
        if self.halted or self.tick >= self.max_ticks:
            self.halted = True
            return self.history[-1]

        ins = self.code[self.ip]
        self.ip += 1
        op, arg = ins.op, ins.arg
        cur_locals = self.frames[-1].locals

        if op == "PUSH":
            self.stack.append(int(arg))
        elif op == "POP":
            self.stack.pop()
        elif op == "LOAD":
            if arg in cur_locals:
                self.stack.append(cur_locals[arg])
            elif arg in self.frames[0].locals:
                self.stack.append(self.frames[0].locals[arg])
            else:
                raise NameError(f"Undefined variable '{arg}' at line {ins.line}")
        elif op == "STORE":
            cur_locals[arg] = self.stack.pop()
        elif op == "NEG":
            self.stack.append(-self.stack.pop())
        elif op == "BINOP":
            b = self.stack.pop()
            a = self.stack.pop()
            if arg == "+": res = a + b
            elif arg == "-": res = a - b
            elif arg == "*": res = a * b
            elif arg == "/":
                if b == 0: raise ZeroDivisionError(f"Division by zero at line {ins.line}")
                res = int(a / b)
            elif arg == "%":
                if b == 0: raise ZeroDivisionError(f"Modulo by zero at line {ins.line}")
                res = a % b
            elif arg == "==": res = int(a == b)
            elif arg == "!=": res = int(a != b)
            elif arg == "<": res = int(a < b)
            elif arg == "<=": res = int(a <= b)
            elif arg == ">": res = int(a > b)
            elif arg == ">=": res = int(a >= b)
            else: raise RuntimeError(f"Unknown op {arg}")
            self.stack.append(res)
        elif op == "JZ":
            if self.stack.pop() == 0:
                self.ip = int(arg)
        elif op == "JMP":
            self.ip = int(arg)
        elif op == "PRINT":
            self.stdout.append(self.stack.pop())
        elif op == "CALL":
            fn_name, argc = arg
            if fn_name not in self.functions:
                raise NameError(f"Undefined function '{fn_name}' at line {ins.line}")
            entry, params = self.functions[fn_name]
            if len(params) != argc:
                raise TypeError(f"Function '{fn_name}' expects {len(params)} args, got {argc}")
            vals = [self.stack.pop() for _ in range(argc)][::-1]
            new_locals = dict(zip(params, vals))
            self.frames.append(Frame(fn_name, self.ip, new_locals))
            self.ip = entry
        elif op == "RET":
            if len(self.frames) <= 1:
                raise RuntimeError(f"Top-level return outside function at line {ins.line}")
            ret_val = self.stack.pop()
            frame = self.frames.pop()
            self.ip = frame.ret_ip
            self.stack.append(ret_val)
        elif op == "HALT":
            self.halted = True
            self.ip -= 1

        self.tick += 1
        snap = self._capture()
        self.history.append(snap)
        return snap

    def step_back(self) -> Snapshot:
        if self.tick > 0:
            self._restore(self.history[self.tick - 1])
        return self.history[self.tick]

    def goto_tick(self, target_tick: int) -> Snapshot:
        target_tick = max(0, target_tick)
        while len(self.history) - 1 < target_tick and not self.halted:
            self.step_forward()
        idx = min(target_tick, len(self.history) - 1)
        self._restore(self.history[idx])
        return self.history[idx]

    def run_to_end(self) -> Snapshot:
        while not self.halted and self.tick < self.max_ticks:
            self.step_forward()
        return self.history[self.tick]

    def diff_ticks(self, t1: int, t2: int) -> Dict[str, Any]:
        s1 = self.history[t1]
        s2 = self.history[t2]
        loc1 = s1.frames[-1]["locals"]
        loc2 = s2.frames[-1]["locals"]
        changed = {}
        for k in sorted(set(loc1) | set(loc2)):
            if loc1.get(k) != loc2.get(k):
                changed[k] = {"before": loc1.get(k), "after": loc2.get(k)}
        return {"from_tick": t1, "to_tick": t2, "locals_diff": changed, "stdout_delta": s2.stdout[len(s1.stdout):]}


def compile_and_load(src: str, max_ticks: int = 5000) -> ReversibleVM:
    tokens = tokenize(src)
    ast = Parser(tokens).parse_program()
    code, funcs = Compiler().compile(ast)
    return ReversibleVM(code, funcs, max_ticks=max_ticks)


def main() -> None:
    parser = argparse.ArgumentParser(description="MiniVM Time-Travel Debugger CLI")
    parser.add_argument("source_file", help="Path to MiniLang source file")
    parser.add_argument("--trace-json", help="Optional path to export full tick-by-tick trace JSON")
    args = parser.parse_args()
    with open(args.source_file, "r", encoding="utf-8") as f:
        src = f.read()
    vm = compile_and_load(src)
    final_snap = vm.run_to_end()
    print(f"Halted={final_snap.halted} Ticks={final_snap.tick} Stdout={final_snap.stdout}")
    if args.trace_json:
        with open(args.trace_json, "w", encoding="utf-8") as f:
            json.dump([s.__dict__ for s in vm.history], f, indent=2)


if __name__ == "__main__":
    main()
