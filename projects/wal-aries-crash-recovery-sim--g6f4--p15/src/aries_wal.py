"""ARIES Write-Ahead Logging (WAL) Crash Recovery Simulator (V2: abort, fuzzy checkpoint, mid-recovery crash)."""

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
    ckpt_att: dict[int, tuple[str, int]] | None = None
    ckpt_dpt: dict[str, int] | None = None


class ARIESEngine:
    def __init__(self, initial_pages: dict[str, int]) -> None:
        self.disk_pages: dict[str, tuple[int, int]] = {k: (0, v) for k, v in initial_pages.items()}
        self.buffer_pool: dict[str, tuple[int, int]] = copy.deepcopy(self.disk_pages)
        self.wal: list[LogRecord] = []
        self.tx_last_lsn: dict[int, int] = {}
        self.tx_status: dict[int, str] = {}
        self.dirty_pages: dict[str, int] = {}
        self.last_ckpt_lsn: int | None = None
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
                lsn=self.next_lsn, tx_id=tx_id, kind="UPDATE",
                prev_lsn=self.tx_last_lsn.get(tx_id), page_id=page_id,
                before_val=old_val, after_val=new_val,
            )
        )
        self.tx_status[tx_id] = "ACTIVE"
        self.dirty_pages.setdefault(page_id, lsn)
        self.buffer_pool[page_id] = (lsn, new_val)
        return lsn

    def steal_flush_page(self, page_id: str) -> None:
        self.disk_pages[page_id] = self.buffer_pool[page_id]
        self.dirty_pages.pop(page_id, None)

    def commit(self, tx_id: int) -> int:
        lsn = self._append(LogRecord(lsn=self.next_lsn, tx_id=tx_id, kind="COMMIT", prev_lsn=self.tx_last_lsn.get(tx_id)))
        self.tx_status[tx_id] = "COMMITTED"
        return lsn

    def abort(self, tx_id: int) -> int:
        lsn = self._append(LogRecord(lsn=self.next_lsn, tx_id=tx_id, kind="ABORT", prev_lsn=self.tx_last_lsn.get(tx_id)))
        self.tx_status[tx_id] = "ABORTING"
        return lsn

    def checkpoint(self) -> int:
        att_snap = {tx: (st, self.tx_last_lsn[tx]) for tx, st in self.tx_status.items() if st != "ENDED"}
        dpt_snap = dict(self.dirty_pages)
        lsn = self._append(LogRecord(lsn=self.next_lsn, tx_id=0, kind="CHECKPOINT", ckpt_att=att_snap, ckpt_dpt=dpt_snap))
        self.last_ckpt_lsn = lsn
        return lsn

    def crash(self) -> None:
        self.buffer_pool = copy.deepcopy(self.disk_pages)
        self.tx_last_lsn.clear()
        self.tx_status.clear()
        self.dirty_pages.clear()

    def recover(self, crash_after_undos: int | None = None) -> dict:
        """ARIES 3-phase recovery with optional fuzzy-checkpoint start and mid-undo crash injection."""
        lsn_map = {r.lsn: r for r in self.wal}
        att: dict[int, tuple[str, int]] = {}
        dpt: dict[str, int] = {}
        start_idx = 0

        if self.last_ckpt_lsn is not None and self.last_ckpt_lsn in lsn_map:
            ckpt = lsn_map[self.last_ckpt_lsn]
            att = copy.deepcopy(ckpt.ckpt_att or {})
            dpt = copy.deepcopy(ckpt.ckpt_dpt or {})
            start_idx = next(i for i, r in enumerate(self.wal) if r.lsn == self.last_ckpt_lsn) + 1

        # 1. Analysis
        for r in self.wal[start_idx:]:
            if r.tx_id > 0:
                if r.kind == "COMMIT":
                    att[r.tx_id] = ("COMMITTED", r.lsn)
                elif r.kind == "END":
                    att.pop(r.tx_id, None)
                elif r.kind in ("UPDATE", "ABORT", "CLR"):
                    prev_st = att.get(r.tx_id, ("ACTIVE", r.lsn))[0]
                    att[r.tx_id] = ("ABORTING" if r.kind == "ABORT" else prev_st, r.lsn)
            if r.kind in ("UPDATE", "CLR") and r.page_id is not None:
                dpt.setdefault(r.page_id, r.lsn)

        losers = {tx: lsn for tx, (st, lsn) in att.items() if st in ("ACTIVE", "ABORTING")}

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

        # 3. Undo losers in reverse LSN order with CLRs
        undo_applied = 0
        to_undo = dict(losers)
        crashed_mid_undo = False
        while to_undo:
            tx_id = max(to_undo, key=lambda t: to_undo[t])
            cur_lsn = to_undo[tx_id]
            rec = lsn_map[cur_lsn]
            if rec.kind == "UPDATE" and rec.page_id is not None:
                clr_lsn = self._append(
                    LogRecord(
                        lsn=self.next_lsn, tx_id=tx_id, kind="CLR",
                        prev_lsn=self.tx_last_lsn.get(tx_id, cur_lsn),
                        page_id=rec.page_id, before_val=rec.after_val,
                        after_val=rec.before_val, undo_next_lsn=rec.prev_lsn,
                    )
                )
                lsn_map[clr_lsn] = self.wal[-1]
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

            if crash_after_undos is not None and undo_applied >= crash_after_undos and to_undo:
                crashed_mid_undo = True
                self.crash()
                break

        if not crashed_mid_undo:
            self.disk_pages = copy.deepcopy(self.buffer_pool)
        return {
            "losers_found": sorted(losers.keys()),
            "redo_applied": redo_applied,
            "undo_applied": undo_applied,
            "crashed_mid_undo": crashed_mid_undo,
            "final_pages": {k: v[1] for k, v in self.disk_pages.items()},
        }


if __name__ == "__main__":
    eng = ARIESEngine({"A": 100, "B": 200})
    eng.update(1, "A", 150)
    eng.commit(1)
    eng.checkpoint()
    eng.update(2, "B", 500)
    eng.update(2, "B", 999)
    eng.steal_flush_page("B")
    eng.crash()
    mid = eng.recover(crash_after_undos=1)
    final = eng.recover()
    out = Path(__file__).resolve().parent.parent / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps({"mid_crash": mid, "final": final}, indent=2), encoding="utf-8")
    print(json.dumps({"mid_crash": mid, "final": final}, indent=2))
