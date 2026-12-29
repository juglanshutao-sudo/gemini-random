"""ARIES Write-Ahead Logging (WAL) Crash Recovery Simulator (STEAL/NO-FORCE, Analysis/Redo/Undo/CLR)."""

from __future__ import annotations
import copy
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class LogRecord:
    lsn: int
    tx_id: int
    kind: str  # UPDATE, COMMIT, ABORT, CLR, END, CHECKPOINT
    prev_lsn: int | None = None
    page_id: str | None = None
    before_val: int | None = None
    after_val: int | None = None
    undo_next_lsn: int | None = None


class ARIESEngine:
    def __init__(self, initial_pages: dict[str, int]) -> None:
        self.disk_pages: dict[str, tuple[int, int]] = {k: (0, v) for k, v in initial_pages.items()}  # page -> (pageLSN, val)
        self.buffer_pool: dict[str, tuple[int, int]] = copy.deepcopy(self.disk_pages)
        self.wal: list[LogRecord] = []
        self.tx_last_lsn: dict[int, int] = {}
        self.next_lsn = 1

    def _append(self, rec: LogRecord) -> int:
        self.wal.append(rec)
        if rec.tx_id > 0:
            self.tx_last_lsn[rec.tx_id] = rec.lsn
        self.next_lsn += 1
        return rec.lsn

    def update(self, tx_id: int, page_id: str, new_val: int) -> int:
        _, old_val = self.buffer_pool[page_id]
        lsn = self._append(
            LogRecord(
                lsn=self.next_lsn,
                tx_id=tx_id,
                kind="UPDATE",
                prev_lsn=self.tx_last_lsn.get(tx_id),
                page_id=page_id,
                before_val=old_val,
                after_val=new_val,
            )
        )
        self.buffer_pool[page_id] = (lsn, new_val)
        return lsn

    def steal_flush_page(self, page_id: str) -> None:
        """STEAL policy: flush dirty page to disk before transaction commits."""
        self.disk_pages[page_id] = self.buffer_pool[page_id]

    def commit(self, tx_id: int) -> int:
        """NO-FORCE commit: only WAL commit record is durable; dirty pages may remain in buffer pool."""
        return self._append(LogRecord(lsn=self.next_lsn, tx_id=tx_id, kind="COMMIT", prev_lsn=self.tx_last_lsn.get(tx_id)))

    def crash(self) -> None:
        """Simulate power loss: volatile buffer pool is wiped, only disk_pages and WAL survive."""
        self.buffer_pool = copy.deepcopy(self.disk_pages)
        self.tx_last_lsn.clear()

    def recover(self) -> dict:
        """Execute ARIES 3-phase recovery: Analysis -> Redo (repeat history) -> Undo (write CLRs)."""
        # 1. Analysis
        att: dict[int, tuple[str, int]] = {}  # tx_id -> (status, last_lsn)
        dpt: dict[str, int] = {}  # page_id -> recLSN
        lsn_map = {r.lsn: r for r in self.wal}

        for r in self.wal:
            if r.tx_id > 0:
                if r.kind == "COMMIT":
                    att[r.tx_id] = ("COMMITTED", r.lsn)
                elif r.kind == "END":
                    att.pop(r.tx_id, None)
                else:
                    att[r.tx_id] = ("ACTIVE", r.lsn)
            if r.kind in ("UPDATE", "CLR") and r.page_id is not None:
                dpt.setdefault(r.page_id, r.lsn)

        losers = {tx: lsn for tx, (st, lsn) in att.items() if st == "ACTIVE"}

        # 2. Redo (repeat history from min recLSN)
        redo_applied = 0
        min_rec_lsn = min(dpt.values()) if dpt else self.next_lsn
        for r in self.wal:
            if r.lsn < min_rec_lsn:
                continue
            if r.kind in ("UPDATE", "CLR") and r.page_id is not None:
                page_lsn, _ = self.buffer_pool[r.page_id]
                if page_lsn < r.lsn:
                    self.buffer_pool[r.page_id] = (r.lsn, r.after_val)
                    redo_applied += 1

        # 3. Undo losers in reverse LSN order, writing CLRs
        undo_applied = 0
        to_undo = dict(losers)
        while to_undo:
            tx_id = max(to_undo, key=lambda t: to_undo[t])
            cur_lsn = to_undo[tx_id]
            rec = lsn_map[cur_lsn]
            if rec.kind == "UPDATE" and rec.page_id is not None:
                clr_lsn = self._append(
                    LogRecord(
                        lsn=self.next_lsn,
                        tx_id=tx_id,
                        kind="CLR",
                        prev_lsn=self.tx_last_lsn.get(tx_id, cur_lsn),
                        page_id=rec.page_id,
                        before_val=rec.after_val,
                        after_val=rec.before_val,
                        undo_next_lsn=rec.prev_lsn,
                    )
                )
                self.buffer_pool[rec.page_id] = (clr_lsn, rec.before_val)
                undo_applied += 1
                next_lsn = rec.prev_lsn
            elif rec.kind == "CLR":
                next_lsn = rec.undo_next_lsn
            else:
                next_lsn = rec.prev_lsn

            if next_lsn is None:
                self._append(LogRecord(lsn=self.next_lsn, tx_id=tx_id, kind="END", prev_lsn=self.tx_last_lsn.get(tx_id)))
                del to_undo[tx_id]
            else:
                to_undo[tx_id] = next_lsn

        self.disk_pages = copy.deepcopy(self.buffer_pool)
        return {
            "losers_found": sorted(losers.keys()),
            "redo_applied": redo_applied,
            "undo_applied": undo_applied,
            "final_pages": {k: v[1] for k, v in self.disk_pages.items()},
        }


if __name__ == "__main__":
    eng = ARIESEngine({"A": 100, "B": 200})
    eng.update(1, "A", 150)  # T1 commits (NO-FORCE: not flushed to disk)
    eng.commit(1)
    eng.update(2, "B", 999)  # T2 uncommitted loser (STEAL: flushed to disk!)
    eng.steal_flush_page("B")
    eng.crash()
    summary = eng.recover()
    out = Path(__file__).resolve().parent.parent / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
