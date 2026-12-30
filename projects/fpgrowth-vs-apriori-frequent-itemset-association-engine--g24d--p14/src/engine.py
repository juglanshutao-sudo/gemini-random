import itertools, math
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, FrozenSet, Iterable, List, Optional, Tuple


class FPNode:
    __slots__ = ("item", "count", "parent", "children", "link")

    def __init__(self, item: Optional[str], count: int, parent: Optional["FPNode"]):
        self.item = item
        self.count = count
        self.parent = parent
        self.children: Dict[str, "FPNode"] = {}
        self.link: Optional["FPNode"] = None


def _build_fptree(weighted_txns: List[Tuple[List[str], int]], min_count: int):
    counts: Dict[str, int] = defaultdict(int)
    for txn, w in weighted_txns:
        for item in txn:
            counts[item] += w
    freq_items = {k: v for k, v in counts.items() if v >= min_count}
    if not freq_items:
        return None, {}

    header: Dict[str, Tuple[int, Optional[FPNode]]] = {k: (v, None) for k, v in freq_items.items()}
    root = FPNode(None, 0, None)
    for txn, w in weighted_txns:
        ordered = [it for it in txn if it in freq_items]
        ordered.sort(key=lambda it: (-freq_items[it], it))
        cur = root
        for it in ordered:
            if it in cur.children:
                cur.children[it].count += w
            else:
                node = FPNode(it, w, cur)
                cur.children[it] = node
                cnt, head = header[it]
                node.link = head
                header[it] = (cnt, node)
            cur = cur.children[it]
    return root, header


def mine_fpgrowth(transactions: List[Iterable[str]], min_support: float) -> Dict[FrozenSet[str], float]:
    n = len(transactions)
    if n == 0:
        return {}
    if not (0.0 < min_support <= 1.0):
        raise ValueError("min_support must be in (0, 1]")
    min_count = max(1, int(math.ceil(min_support * n - 1e-12)))
    weighted = [(list(set(t)), 1) for t in transactions]
    results: Dict[FrozenSet[str], int] = {}

    def recurse(w_txns, prefix: FrozenSet[str]):
        _, header = _build_fptree(w_txns, min_count)
        if not header:
            return
        for item, (cnt, head) in sorted(header.items(), key=lambda kv: (kv[1][0], kv[0])):
            new_set = prefix | frozenset([item])
            results[new_set] = cnt
            cond_patterns = []
            node = head
            while node is not None:
                path = []
                p = node.parent
                while p is not None and p.item is not None:
                    path.append(p.item)
                    p = p.parent
                if path:
                    cond_patterns.append((path, node.count))
                node = node.link
            if cond_patterns:
                recurse(cond_patterns, new_set)

    recurse(weighted, frozenset())
    return {k: v / n for k, v in results.items()}


def mine_apriori(transactions: List[Iterable[str]], min_support: float) -> Dict[FrozenSet[str], float]:
    n = len(transactions)
    if n == 0:
        return {}
    txns = [frozenset(t) for t in transactions]
    if not (0.0 < min_support <= 1.0):
        raise ValueError("min_support must be in (0, 1]")
    min_count = max(1, int(math.ceil(min_support * n - 1e-12)))

    item_counts: Dict[str, int] = defaultdict(int)
    for t in txns:
        for it in t:
            item_counts[it] += 1
    cur_level = {frozenset([k]): v for k, v in item_counts.items() if v >= min_count}
    all_freq = dict(cur_level)

    k = 2
    while cur_level:
        prev_sets = sorted([sorted(s) for s in cur_level.keys()])
        candidates = set()
        for i in range(len(prev_sets)):
            for j in range(i + 1, len(prev_sets)):
                if prev_sets[i][: k - 2] == prev_sets[j][: k - 2]:
                    cand = frozenset(prev_sets[i]) | frozenset(prev_sets[j])
                    # Anti-monotone pruning
                    if all(cand - frozenset([x]) in cur_level for x in cand):
                        candidates.add(cand)
                else:
                    break
        next_level: Dict[FrozenSet[str], int] = {}
        for cand in candidates:
            cnt = sum(1 for t in txns if cand.issubset(t))
            if cnt >= min_count:
                next_level[cand] = cnt
        all_freq.update(next_level)
        cur_level = next_level
        k += 1

    return {s: v / n for s, v in all_freq.items()}


@dataclass(frozen=True)
class AssociationRule:
    antecedent: FrozenSet[str]
    consequent: FrozenSet[str]
    support: float
    confidence: float
    lift: float
    conviction: float


def generate_association_rules(freq_itemsets: Dict[FrozenSet[str], float], min_confidence: float = 0.5) -> List[AssociationRule]:
    rules: List[AssociationRule] = []
    for itemset, sup in freq_itemsets.items():
        if len(itemset) < 2:
            continue
        items = sorted(itemset)
        for r in range(1, len(items)):
            for ant_tuple in itertools.combinations(items, r):
                ant = frozenset(ant_tuple)
                cons = itemset - ant
                sup_ant = freq_itemsets[ant]
                sup_cons = freq_itemsets[cons]
                conf = sup / sup_ant
                if conf >= min_confidence - 1e-12:
                    lift = conf / sup_cons
                    conv = float("inf") if conf >= 1.0 - 1e-12 else (1.0 - sup_cons) / (1.0 - conf)
                    rules.append(AssociationRule(ant, cons, sup, conf, lift, conv))
    rules.sort(key=lambda r: (-r.lift, -r.confidence, sorted(r.antecedent)))
    return rules
