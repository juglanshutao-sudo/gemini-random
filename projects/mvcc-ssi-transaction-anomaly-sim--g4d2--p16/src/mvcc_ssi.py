"""MVCC Database Concurrency Control Simulator (V2): Validated isolation, abort lock cleanup & directed rw-edge graph."""
from __future__ import annotations
from dataclasses import dataclass, field

VALID_ISOLATIONS = {"RC", "SI", "SSI"}


@dataclass
class Version:
    tx_id: int
    commit_ts: int
    value: int


@dataclass
class Transaction:
    tx_id: int
    start_ts: int
    isolation: str
    status: str = "ACTIVE"
    commit_ts: int | None = None
    read_keys: set[str] = field(default_factory=set)
    write_buf: dict[str, int] = field(default_factory=dict)


class MVCCDatabase:
    def __init__(self, initial: dict[str, int]):
        self.ts = 1
        self.versions: dict[str, list[Version]] = {
            k: [Version(tx_id=0, commit_ts=1, value=v)] for k, v in initial.items()
        }
        self.txs: dict[int, Transaction] = {}
        self.next_tx_id = 1
        self.siread_locks: dict[str, set[int]] = {}
        # Directed rw-antidependency edges (reader_id, writer_id)
        self.rw_edges: set[tuple[int, int]] = set()

    def begin(self, isolation: str = "SSI") -> Transaction:
        if isolation not in VALID_ISOLATIONS:
            raise ValueError(f"Unsupported isolation level '{isolation}', expected one of {sorted(VALID_ISOLATIONS)}")
        tx = Transaction(tx_id=self.next_tx_id, start_ts=self.ts, isolation=isolation)
        self.next_tx_id += 1
        self.txs[tx.tx_id] = tx
        return tx

    def _abort(self, tx: Transaction) -> bool:
        tx.status = "ABORTED"
        for k in list(tx.read_keys):
            if k in self.siread_locks:
                self.siread_locks[k].discard(tx.tx_id)
        self.rw_edges = {(u, v) for (u, v) in self.rw_edges if u != tx.tx_id and v != tx.tx_id}
        return False

    def read(self, tx: Transaction, key: str) -> int:
        if tx.status != "ACTIVE":
            raise RuntimeError(f"Tx {tx.tx_id} is {tx.status}")
        if key in tx.write_buf:
            return tx.write_buf[key]
        tx.read_keys.add(key)
        if tx.isolation == "SSI":
            self.siread_locks.setdefault(key, set()).add(tx.tx_id)
        snap_ts = self.ts if tx.isolation == "RC" else tx.start_ts
        vers = self.versions.get(key, [])
        chosen = None
        for v in vers:
            if v.commit_ts <= snap_ts:
                chosen = v
        if tx.isolation == "SSI":
            for v in vers:
                if v.commit_ts > snap_ts and v.tx_id != tx.tx_id:
                    writer = self.txs.get(v.tx_id)
                    if writer and writer.status == "COMMITTED":
                        self.rw_edges.add((tx.tx_id, writer.tx_id))
        return chosen.value if chosen is not None else 0

    def write(self, tx: Transaction, key: str, value: int) -> None:
        if tx.status != "ACTIVE":
            raise RuntimeError(f"Tx {tx.tx_id} is {tx.status}")
        tx.write_buf[key] = value

    def commit(self, tx: Transaction) -> bool:
        if tx.status != "ACTIVE":
            return False
        if tx.isolation in {"SI", "SSI"}:
            for k in tx.write_buf:
                for v in self.versions.get(k, []):
                    if v.commit_ts > tx.start_ts:
                        return self._abort(tx)

        if tx.isolation == "SSI":
            prospective_edges = set(self.rw_edges)
            for k in tx.write_buf:
                for reader_id in self.siread_locks.get(k, set()):
                    if reader_id == tx.tx_id:
                        continue
                    reader = self.txs[reader_id]
                    # Only track committed or active readers whose snapshot precedes our commit
                    if reader.status == "COMMITTED" and (reader.commit_ts or 0) > tx.start_ts:
                        prospective_edges.add((reader_id, tx.tx_id))
                    elif reader.status == "ACTIVE":
                        prospective_edges.add((reader_id, tx.tx_id))
            # Check for dangerous structure: two adjacent rw-edges involving at least one committed tx + committing tx
            has_in = any(v == tx.tx_id and self.txs[u].status == "COMMITTED" for (u, v) in prospective_edges)
            has_out = any(u == tx.tx_id and self.txs[v].status == "COMMITTED" for (u, v) in prospective_edges)
            if has_in and has_out:
                return self._abort(tx)
            # Also check if a committed pivot now has both incoming and outgoing rw-edges
            for (u, v) in prospective_edges:
                if v == tx.tx_id and self.txs[u].status == "COMMITTED":
                    if any(b == u for (_, b) in prospective_edges):
                        return self._abort(tx)
            self.rw_edges = prospective_edges

        self.ts += 1
        tx.commit_ts = self.ts
        tx.status = "COMMITTED"
        for k, val in tx.write_buf.items():
            self.versions.setdefault(k, []).append(Version(tx_id=tx.tx_id, commit_ts=tx.commit_ts, value=val))
        return True
