#!/usr/bin/env python3
"""
P16: Earley (1970) General Context-Free Grammar Chart Parser Engine
Supports left recursion, right recursion, epsilon/nullable rules, and ambiguous grammars.
Batch: 20270102-gem-102z8 (gem102z8)
"""
import argparse
import random
import time
from collections import deque


class EarleyParser:
    def __init__(self, grammar: dict, start: str):
        """grammar: dict[str, list[tuple[str, ...]]] where uppercase/in-grammar keys are nonterminals."""
        self.grammar = {nt: [tuple(rhs) for rhs in prods] for nt, prods in grammar.items()}
        if start not in grammar:
            raise ValueError(f'Start symbol {start!r} not in grammar')
        self.start = start
        self.nonterminals = set(self.grammar.keys())
        self.nullable = self._compute_nullable()

    def _compute_nullable(self) -> set:
        nullable = set()
        changed = True
        while changed:
            changed = False
            for nt, prods in self.grammar.items():
                if nt in nullable:
                    continue
                for rhs in prods:
                    if all(sym in nullable for sym in rhs):
                        nullable.add(nt)
                        changed = True
                        break
        return nullable

    def recognize(self, tokens: list) -> bool:
        n = len(tokens)
        charts = [set() for _ in range(n + 1)]
        queues = [deque() for _ in range(n + 1)]

        def add(idx, state):
            if state not in charts[idx]:
                charts[idx].add(state)
                queues[idx].append(state)

        for rhs in self.grammar[self.start]:
            add(0, (self.start, rhs, 0, 0))

        for i in range(n + 1):
            while queues[i]:
                lhs, rhs, dot, origin = queues[i].popleft()
                if dot < len(rhs):
                    nxt = rhs[dot]
                    if nxt in self.nonterminals:
                        # Predictor
                        for prod in self.grammar[nxt]:
                            add(i, (nxt, prod, 0, i))
                        # Aycock-Horspool (2002) nullable handling
                        if nxt in self.nullable:
                            add(i, (lhs, rhs, dot + 1, origin))
                    elif i < n and tokens[i] == nxt:
                        # Scanner
                        add(i + 1, (lhs, rhs, dot + 1, origin))
                else:
                    # Completer
                    for p_lhs, p_rhs, p_dot, p_orig in list(charts[origin]):
                        if p_dot < len(p_rhs) and p_rhs[p_dot] == lhs:
                            add(i, (p_lhs, p_rhs, p_dot + 1, p_orig))

        return any(lhs == self.start and dot == len(rhs) and orig == 0 for lhs, rhs, dot, orig in charts[n])


def _oracle_arith(tokens: list) -> bool:
    """Reference recursive-descent recognizer for E -> E + T | T; T -> T * F | F; F -> ( E ) | n"""
    pos = [0]
    def parse_E():
        if not parse_T(): return False
        while pos[0] < len(tokens) and tokens[pos[0]] == "+":
            pos[0] += 1
            if not parse_T(): return False
        return True
    def parse_T():
        if not parse_F(): return False
        while pos[0] < len(tokens) and tokens[pos[0]] == "*":
            pos[0] += 1
            if not parse_F(): return False
        return True
    def parse_F():
        if pos[0] >= len(tokens): return False
        if tokens[pos[0]] == "n":
            pos[0] += 1; return True
        if tokens[pos[0]] == "(":
            pos[0] += 1
            if not parse_E(): return False
            if pos[0] < len(tokens) and tokens[pos[0]] == ")":
                pos[0] += 1; return True
        return False
    return parse_E() and pos[0] == len(tokens)


def self_test() -> int:
    # 1. Left-recursive arithmetic grammar
    arith_cfg = {
        "E": [("E", "+", "T"), ("T",)],
        "T": [("T", "*", "F"), ("F",)],
        "F": [("(", "E", ")"), ("n",)],
    }
    ep = EarleyParser(arith_cfg, "E")
    rng = random.Random(2027)
    alphabet = ["n", "+", "*", "(", ")"]
    valid_cnt = 0
    for step in range(3000):
        # Mix random strings and structured valid/mutated expressions
        if step % 3 == 0:
            toks = ["n"]
            for _ in range(rng.randint(0, 6)):
                op = rng.choice(["+", "*"])
                toks = (["("] + toks + [")"]) if rng.random() < 0.35 else toks
                toks = toks + [op, "n"]
            if rng.random() < 0.25:
                toks.insert(rng.randrange(len(toks) + 1), rng.choice(alphabet))
        else:
            toks = [rng.choice(alphabet) for _ in range(rng.randint(1, 9))]
        got = ep.recognize(toks)
        exp = _oracle_arith(toks)
        assert got == exp, f"Mismatch on {toks}: earley={got}, oracle={exp}"
        if got:
            valid_cnt += 1

    # 2. Nullable + ambiguous balanced-parens grammar: S -> S S | ( S ) | eps
    null_cfg = {"S": [("S", "S"), ("(", "S", ")"), ()]}
    ep_null = EarleyParser(null_cfg, "S")
    assert ep_null.recognize([]) is True
    assert ep_null.recognize(list("(()())")) is True
    assert ep_null.recognize(list("(()")) is False

    # 3. Micro-benchmark on length-51 valid expression
    long_expr = ["n"] + ["+", "n"] * 25
    t0 = time.perf_counter()
    for _ in range(100):
        assert ep.recognize(long_expr) is True
    ms = (time.perf_counter() - t0) * 1000.0
    print(f"EARLEY PARSER SELF-TEST PASS: fuzz=3000 (valid={valid_cnt}), nullable_ambig=OK, 100x51tok_ms={ms:.2f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Earley CFG Chart Parser Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        raise SystemExit(self_test())
    raise SystemExit(self_test())


if __name__ == "__main__":
    main()
