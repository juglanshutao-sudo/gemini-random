"""Conflict-free Replicated Data Types (V2): G-Counter, PN-Counter, OR-Set, LWW-Set, and RGA."""
from __future__ import annotations
import json
import pathlib
from typing import Dict, List, Set, Tuple


class GCounter:
    def __init__(self, replica_id: str):
        self.rid = replica_id
        self.counts: Dict[str, int] = {}

    def inc(self, delta: int = 1) -> None:
        if delta < 0:
            raise ValueError("GCounter delta must be >= 0")
        self.counts[self.rid] = self.counts.get(self.rid, 0) + delta

    def value(self) -> int:
        return sum(self.counts.values())

    def merge(self, other: "GCounter") -> None:
        for k, v in other.counts.items():
            self.counts[k] = max(self.counts.get(k, 0), v)


class PNCounter:
    def __init__(self, replica_id: str):
        self.p = GCounter(replica_id)
        self.n = GCounter(replica_id)

    def inc(self, delta: int = 1) -> None:
        self.p.inc(delta)

    def dec(self, delta: int = 1) -> None:
        self.n.inc(delta)

    def value(self) -> int:
        return self.p.value() - self.n.value()

    def merge(self, other: "PNCounter") -> None:
        self.p.merge(other.p)
        self.n.merge(other.n)


class ORSet:
    """Add-wins Observed-Remove Set."""

    def __init__(self, replica_id: str):
        self.rid = replica_id
        self._seq = 0
        self.adds: Dict[str, Set[Tuple[str, int]]] = {}
        self.removes: Dict[str, Set[Tuple[str, int]]] = {}

    def add(self, elem: str) -> None:
        self._seq += 1
        self.adds.setdefault(elem, set()).add((self.rid, self._seq))

    def remove(self, elem: str) -> None:
        if elem in self.adds:
            self.removes.setdefault(elem, set()).update(self.adds[elem])

    def elements(self) -> Set[str]:
        return {e for e, tags in self.adds.items() if tags - self.removes.get(e, set())}

    def merge(self, other: "ORSet") -> None:
        for e, tags in other.adds.items():
            self.adds.setdefault(e, set()).update(tags)
        for e, tags in other.removes.items():
            self.removes.setdefault(e, set()).update(tags)


class LWWSet:
    """Last-Write-Wins Element Set with configurable tie-break bias ('add' or 'remove')."""

    def __init__(self, bias: str = "add"):
        if bias not in ("add", "remove"):
            raise ValueError("bias must be 'add' or 'remove'")
        self.bias = bias
        self.add_ts: Dict[str, float] = {}
        self.rem_ts: Dict[str, float] = {}

    def add(self, elem: str, ts: float) -> None:
        self.add_ts[elem] = max(self.add_ts.get(elem, float("-inf")), float(ts))

    def remove(self, elem: str, ts: float) -> None:
        self.rem_ts[elem] = max(self.rem_ts.get(elem, float("-inf")), float(ts))

    def elements(self) -> Set[str]:
        out = set()
        for e, a_t in self.add_ts.items():
            r_t = self.rem_ts.get(e, float("-inf"))
            if (a_t >= r_t) if self.bias == "add" else (a_t > r_t):
                out.add(e)
        return out

    def merge(self, other: "LWWSet") -> None:
        for e, t in other.add_ts.items():
            self.add_ts[e] = max(self.add_ts.get(e, float("-inf")), t)
        for e, t in other.rem_ts.items():
            self.rem_ts[e] = max(self.rem_ts.get(e, float("-inf")), t)


class RGASequence:
    """Replicated Growable Array (RGA) collaborative text CRDT."""

    def __init__(self, replica_id: str):
        self.rid = replica_id
        self.clock = 0
        self.nodes: Dict[Tuple[int, str], dict] = {
            (0, ""): {"val": "", "after": None, "deleted": False}
        }
        self.order: List[Tuple[int, str]] = [(0, "")]

    def _apply_insert(self, nid: Tuple[int, str], val: str, after: Tuple[int, str]) -> None:
        if nid in self.nodes:
            return
        if after not in self.nodes:
            raise KeyError(f"unknown parent node: {after}")
        self.clock = max(self.clock, nid[0])
        self.nodes[nid] = {"val": val, "after": after, "deleted": False}
        idx = self.order.index(after) + 1
        while idx < len(self.order) and self.order[idx] > nid:
            idx += 1
        self.order.insert(idx, nid)

    def insert_after(self, after_id: Tuple[int, str], char: str) -> Tuple[int, str]:
        if after_id not in self.nodes:
            raise KeyError(f"unknown parent node: {after_id}")
        self.clock += 1
        nid = (self.clock, self.rid)
        self._apply_insert(nid, char, after_id)
        return nid

    def delete(self, nid: Tuple[int, str]) -> None:
        if nid in self.nodes and nid != (0, ""):
            self.nodes[nid]["deleted"] = True

    def text(self) -> str:
        return "".join(self.nodes[nid]["val"] for nid in self.order if nid != (0, "") and not self.nodes[nid]["deleted"])

    def merge(self, other: "RGASequence") -> None:
        pending = {nid: nd for nid, nd in other.nodes.items() if nid != (0, "") and nid not in self.nodes}
        while pending:
            progressed = False
            for nid in list(pending.keys()):
                nd = pending[nid]
                if nd["after"] in self.nodes:
                    self._apply_insert(nid, nd["val"], nd["after"])
                    del pending[nid]
                    progressed = True
            if not progressed:
                raise RuntimeError(f"unresolvable orphan RGA nodes: {list(pending.keys())}")
        for nid, nd in other.nodes.items():
            if nd["deleted"] and nid in self.nodes:
                self.nodes[nid]["deleted"] = True


def run_demo() -> dict:
    a, b = RGASequence("A"), RGASequence("B")
    h = (0, "")
    a1 = a.insert_after(h, "H")
    a.insert_after(a1, "i")
    b.insert_after(h, "!")
    a.merge(b); b.merge(a)
    l1, l2 = LWWSet("add"), LWWSet("add")
    l1.add("k", 10.0); l2.remove("k", 10.0)
    l1.merge(l2); l2.merge(l1)
    res = {"rga_converged": a.text() == b.text(), "rga_text": a.text(), "lww_converged": l1.elements() == l2.elements()}
    out = pathlib.Path(__file__).resolve().parents[1] / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
