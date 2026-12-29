"""MVCC Database Concurrency Control Simulator: Read Committed vs Snapshot Isolation (SI) vs SSI."""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Version:
    tx_id: int
    commit_ts: int
    value: int


@dataclass
class Transaction:
    tx_id: int
    start_ts: int
    isolation: str  # "RC", "SI", "SSI"
    status: str = "ACTIVE"  # ACTIVE, COMMITTED, ABORTED
    commit_ts: int | None = None
    read_keys: set[str] = field(default_factory=set)
    write_buf: dict[str, int] = field(default_factory=dict)
    in_conflict: bool = False   # rw-antidependency incoming
    out_conflict: bool = False  # rw-antidependency outgoing


class MVCCDatabase:
    def __init__(self, initial: dict[str, int]):
        self.ts = 1
        self.versions: dict[str, list[Version]] = {
            k: [Version(tx_id=0, commit_ts=1, value=v)] for k, v in initial.items()
        }
        self.txs: dict[int, Transaction] = {}
        self.next_tx_id = 1
        # SIREAD predicate/tuple locks: key -> set of tx_ids that read key under SSI
        self.siread_locks: dict[str, set[int]] = {}

    def begin(self, isolation: str = "SSI") -> Transaction:
        tx = Transaction(tx_id=self.next_tx_id, start_ts=self.ts, isolation=isolation)
        self.next_tx_id += 1
        self.txs[tx.tx_id] = tx
        return tx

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
        # If SSI reader sees older version while a newer committed version exists -> rw edge tx --rw--> writer
        if tx.isolation == "SSI":
            for v in vers:
                if v.commit_ts > snap_ts and v.tx_id != tx.tx_id:
                    writer = self.txs.get(v.tx_id)
                    if writer and writer.status == "COMMITTED":
                        tx.out_conflict = True
                        writer.in_conflict = True
        return chosen.value if chosen is not None else 0

    def write(self, tx: Transaction, key: str, value: int) -> None:
        if tx.status != "ACTIVE":
            raise RuntimeError(f"Tx {tx.tx_id} is {tx.status}")
        tx.write_buf[key] = value

    def commit(self, tx: Transaction) -> bool:
        if tx.status != "ACTIVE":
            return False
        # 1. First-committer-wins write-write conflict check for SI & SSI
        if tx.isolation in {"SI", "SSI"}:
            for k in tx.write_buf:
                for v in self.versions.get(k, []):
                    if v.commit_ts > tx.start_ts:
                        tx.status = "ABORTED"
                        return False

        # 2. SSI dangerous structure detection (rw-antidependency pivot T1 --rw--> T2 --rw--> T3)
        if tx.isolation == "SSI":
            for k in tx.write_buf:
                for reader_id in self.siread_locks.get(k, set()):
                    if reader_id == tx.tx_id:
                        continue
                    reader = self.txs[reader_id]
                    # Concurrent reader whose snapshot precedes our commit
                    if reader.status in {"ACTIVE", "COMMITTED"} and (
                        reader.commit_ts is None or reader.commit_ts > tx.start_ts
                    ):
                        reader.out_conflict = True
                        tx.in_conflict = True
                        if reader.in_conflict and reader.out_conflict and reader.status == "COMMITTED":
                            tx.status = "ABORTED"
                            return False
            if tx.in_conflict and tx.out_conflict:
                tx.status = "ABORTED"
                return False

        self.ts += 1
        tx.commit_ts = self.ts
        tx.status = "COMMITTED"
        for k, val in tx.write_buf.items():
            self.versions.setdefault(k, []).append(Version(tx_id=tx.tx_id, commit_ts=tx.commit_ts, value=val))
        return True
