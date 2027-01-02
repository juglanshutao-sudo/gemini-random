"""Zero-dependency Pratt Top-Down Operator Precedence Parser & AST Evaluator."""
from dataclasses import dataclass
import math
import re
from typing import Dict, List, Optional, Tuple

TOKEN_RE = re.compile(r"\s*(?:((?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?)|([A-Za-z_][A-Za-z0-9_]*)|(\*{2}|//|[+\-*/%^(),]))")


@dataclass(frozen=True)
class Num:
    value: float


@dataclass(frozen=True)
class Var:
    name: str


@dataclass(frozen=True)
class Unary:
    op: str
    expr: object


@dataclass(frozen=True)
class Binary:
    op: str
    left: object
    right: object


@dataclass(frozen=True)
class Call:
    name: str
    args: Tuple[object, ...]


INFIX_BP: Dict[str, Tuple[int, int]] = {
    "+": (10, 11),
    "-": (10, 11),
    "*": (20, 21),
    "/": (20, 21),
    "//": (20, 21),
    "%": (20, 21),
    "^": (31, 30),   # right-associative
    "**": (31, 30),  # right-associative
}
PREFIX_BP = 25


def tokenize(src: str) -> List[Tuple[str, str]]:
    if not isinstance(src, str) or not src.strip():
        raise ValueError("expression must be a non-empty string")
    tokens = []
    pos = 0
    n = len(src)
    while pos < n:
        if src[pos].isspace():
            pos += 1
            continue
        m = TOKEN_RE.match(src, pos)
        if not m:
            raise ValueError(f"unexpected character at {pos}: {src[pos]!r}")
        if m.group(1):
            tokens.append(("NUM", m.group(1)))
        elif m.group(2):
            tokens.append(("IDENT", m.group(2)))
        else:
            tokens.append(("OP", m.group(3)))
        pos = m.end()
    return tokens


class PrattParser:
    def __init__(self, tokens: List[Tuple[str, str]]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Optional[Tuple[str, str]]:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self) -> Tuple[str, str]:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def parse(self, min_bp: int = 0) -> object:
        tok = self.peek()
        if tok is None:
            raise ValueError("unexpected end of expression")
        kind, text = self.consume()
        if kind == "NUM":
            lhs: object = Num(float(text))
        elif kind == "IDENT":
            if self.peek() == ("OP", "("):
                self.consume()
                args = []
                if self.peek() != ("OP", ")"):
                    while True:
                        args.append(self.parse(0))
                        if self.peek() == ("OP", ","):
                            self.consume()
                        else:
                            break
                if self.peek() != ("OP", ")"):
                    raise ValueError("expected ')' after function arguments")
                self.consume()
                lhs = Call(text, tuple(args))
            else:
                lhs = Var(text)
        elif kind == "OP" and text in ("+", "-"):
            rhs = self.parse(PREFIX_BP)
            lhs = Unary(text, rhs)
        elif kind == "OP" and text == "(":
            lhs = self.parse(0)
            if self.peek() != ("OP", ")"):
                raise ValueError("unclosed '('")
            self.consume()
        else:
            raise ValueError(f"unexpected token: {text!r}")

        while True:
            nxt = self.peek()
            if nxt is None or nxt[0] != "OP" or nxt[1] not in INFIX_BP:
                break
            op = nxt[1]
            lbp, rbp = INFIX_BP[op]
            if lbp < min_bp:
                break
            self.consume()
            rhs = self.parse(rbp)
            lhs = Binary(op, lhs, rhs)
        return lhs


def parse_expr(src: str) -> object:
    p = PrattParser(tokenize(src))
    ast = p.parse(0)
    if p.peek() is not None:
        raise ValueError(f"trailing token: {p.peek()}")
    return ast


SAFE_FUNCS = {
    "sin": math.sin,
    "cos": math.cos,
    "sqrt": math.sqrt,
    "abs": abs,
    "min": min,
    "max": max,
}


def eval_ast(node: object, env: Optional[Dict[str, float]] = None) -> float:
    env = env or {}
    if isinstance(node, Num):
        if not math.isfinite(node.value):
            raise ValueError('numeric literal overflow')
        return node.value
    if isinstance(node, Var):
        if node.name not in env:
            raise ValueError(f"undefined variable: {node.name}")
        v = env[node.name]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f"invalid variable value for {node.name}")
        return float(v)
    if isinstance(node, Unary):
        v = eval_ast(node.expr, env)
        return -v if node.op == "-" else v
    if isinstance(node, Binary):
        a = eval_ast(node.left, env)
        b = eval_ast(node.right, env)
        if node.op == "+":
            return a + b
        if node.op == "-":
            return a - b
        if node.op == "*":
            return a * b
        if node.op == "/":
            if b == 0:
                raise ZeroDivisionError("division by zero")
            return a / b
        if node.op == "//":
            if b == 0:
                raise ZeroDivisionError("floor division by zero")
            return float(math.floor(a / b))
        if node.op == "%":
            if b == 0:
                raise ZeroDivisionError("modulo by zero")
            return a % b
        if node.op in ("^", "**"):
            if a < 0 and not float(b).is_integer():
                raise ValueError('negative base with fractional exponent')
            try:
                res = float(a ** b)
            except OverflowError as exc:
                raise ValueError('exponentiation overflow') from exc
            if not math.isfinite(res):
                raise ValueError('non-finite exponentiation result')
            return res
    if isinstance(node, Call):
        if node.name not in SAFE_FUNCS:
            raise ValueError(f"unknown function: {node.name}")
        args = [eval_ast(a, env) for a in node.args]
        try:
            res = float(SAFE_FUNCS[node.name](*args))
        except TypeError as exc:
            raise ValueError(f'invalid arguments for {node.name}') from exc
        if not math.isfinite(res):
            raise ValueError('non-finite function result')
        return res
    raise ValueError(f"unknown AST node: {node}")
