"""Jay Earley General Context-Free Grammar Chart Parser with Left-Recursion, Epsilon & Parse-Forest Support."""
from __future__ import annotations
import json
import os
from dataclasses import dataclass
from typing import Dict, List, Sequence, Set, Tuple


@dataclass(frozen=True)
class EarleyState:
    lhs: str
    rhs: Tuple[str, ...]
    dot: int
    origin: int

    def next_sym(self) -> str | None:
        return self.rhs[self.dot] if self.dot < len(self.rhs) else None

    def is_complete(self) -> bool:
        return self.dot >= len(self.rhs)


class EarleyParser:
    def __init__(self, grammar: Dict[str, List[Tuple[str, ...]]], start: str):
        self.grammar = grammar
        self.start = start
        self.nonterminals: Set[str] = set(grammar.keys())
        self.nullable: Set[str] = self._compute_nullable()

    def _compute_nullable(self) -> Set[str]:
        nulls: Set[str] = set()
        changed = True
        while changed:
            changed = False
            for lhs, prods in self.grammar.items():
                if lhs in nulls:
                    continue
                for rhs in prods:
                    if all(sym in nulls for sym in rhs):
                        nulls.add(lhs)
                        changed = True
                        break
        return nulls

    def parse(self, tokens: Sequence[str]) -> Tuple[bool, List[List[EarleyState]], Dict[Tuple[int, EarleyState], List[Tuple]]]:
        n = len(tokens)
        charts: List[List[EarleyState]] = [[] for _ in range(n + 1)]
        seen: List[Set[EarleyState]] = [set() for _ in range(n + 1)]
        backptrs: Dict[Tuple[int, EarleyState], List[Tuple]] = {}

        def add_state(pos: int, st: EarleyState, bp=None):
            if st not in seen[pos]:
                seen[pos].add(st)
                charts[pos].append(st)
            if bp is not None:
                lst = backptrs.setdefault((pos, st), [])
                if bp not in lst:
                    lst.append(bp)

        start_state = EarleyState("$ROOT", (self.start,), 0, 0)
        add_state(0, start_state)

        for i in range(n + 1):
            idx = 0
            while idx < len(charts[i]):
                st = charts[i][idx]
                idx += 1
                if not st.is_complete():
                    nxt = st.next_sym()
                    if nxt in self.nonterminals:
                        # Predict
                        for rhs in self.grammar[nxt]:
                            add_state(i, EarleyState(nxt, rhs, 0, i))
                        # Aycock-Horspool nullable advancement
                        if nxt in self.nullable:
                            add_state(i, EarleyState(st.lhs, st.rhs, st.dot + 1, st.origin), ("null", st, nxt, i))
                    elif i < n and nxt == tokens[i]:
                        # Scan
                        add_state(i + 1, EarleyState(st.lhs, st.rhs, st.dot + 1, st.origin), ("scan", st, tokens[i], i))
                else:
                    # Complete
                    for prev in list(charts[st.origin]):
                        if not prev.is_complete() and prev.next_sym() == st.lhs:
                            add_state(i, EarleyState(prev.lhs, prev.rhs, prev.dot + 1, prev.origin), ("comp", prev, st, i))

        goal = EarleyState("$ROOT", (self.start,), 1, 0)
        accepted = goal in seen[n]
        return accepted, charts, backptrs

    def count_trees(self, tokens: Sequence[str], max_depth: int = 32) -> int:
        accepted, _, backptrs = self.parse(tokens)
        if not accepted:
            return 0
        memo: Dict[Tuple[int, EarleyState], int] = {}

        def dfs(pos: int, st: EarleyState, depth: int) -> int:
            if st.dot == 0:
                return 1
            if depth > max_depth:
                return 0
            key = (pos, st)
            if key in memo:
                return memo[key]
            total = 0
            for bp in backptrs.get(key, []):
                kind = bp[0]
                if kind == "scan":
                    _, prev, _, prev_pos = bp
                    total += dfs(prev_pos, prev, depth + 1)
                elif kind == "null":
                    _, prev, _, prev_pos = bp
                    total += dfs(prev_pos, prev, depth + 1)
                elif kind == "comp":
                    _, prev, comp_st, end_pos = bp
                    total += dfs(comp_st.origin, prev, depth + 1) * dfs(end_pos, comp_st, depth + 1)
            memo[key] = total
            return total

        return dfs(len(tokens), EarleyState("$ROOT", (self.start,), 1, 0), 0)


def generate_chart_summary(out_dir: str) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Classic ambiguous expression grammar E -> E + E | E * E | ( E ) | n
    ambig = {"E": [("E", "+", "E"), ("E", "*", "E"), ("(", "E", ")"), ("n",)]}
    parser = EarleyParser(ambig, "E")
    catalan_check = []
    for k in range(1, 7):
        toks = ["n"] + [x for _ in range(k - 1) for x in ("+", "n")]
        acc, charts, _ = parser.parse(toks)
        trees = parser.count_trees(toks)
        catalan_check.append({"operands": k, "tokens": len(toks), "accepted": acc, "parse_trees": trees, "total_chart_states": sum(len(c) for c in charts)})

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=140)
    xs = [r["operands"] for r in catalan_check]
    axes[0].plot(xs, [r["parse_trees"] for r in catalan_check], "o-", lw=2, color="#2563eb")
    axes[0].set_title("Ambiguous Grammar Parse-Forest Count (Catalan C_{k-1})")
    axes[0].set_xlabel("Number of operands k")
    axes[0].set_ylabel("Distinct derivation trees")
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(xs, [r["total_chart_states"] for r in catalan_check], "s-", lw=2, color="#059669")
    axes[1].set_title("Earley Chart Size Scaling (Polynomial vs Exponential Trees)")
    axes[1].set_xlabel("Number of operands k")
    axes[1].set_ylabel("Total Earley chart states")
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "output.png"))
    plt.close(fig)

    summary = {"catalan_parse_forest": catalan_check}
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(json.dumps(generate_chart_summary(out), indent=2))
