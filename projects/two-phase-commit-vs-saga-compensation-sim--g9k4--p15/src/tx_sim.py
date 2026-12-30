"""Distributed transaction simulator: 2PC (Blocking & Presumed-Abort) vs Orchestrated Saga."""
from __future__ import annotations
import json, pathlib
from dataclasses import dataclass, field


@dataclass
class Participant:
    name: str
    balance: int = 100
    locked: bool = False
    prepared_delta: int = 0
    fail_on_prepare: bool = False
    wal_forces: int = 0
    applied_txs: set[str] = field(default_factory=set)
    compensated_txs: set[str] = field(default_factory=set)

    def prepare(self, tx_id: str, delta: int) -> bool:
        if self.fail_on_prepare or self.balance + delta < 0:
            return False
        self.locked = True
        self.prepared_delta = delta
        self.wal_forces += 1  # Force-write PREPARED to WAL
        return True

    def commit(self):
        if self.locked:
            self.balance += self.prepared_delta
            self.prepared_delta = 0
            self.locked = False
            self.wal_forces += 1

    def abort(self, presumed_abort: bool = False):
        self.prepared_delta = 0
        self.locked = False
        if not presumed_abort:
            self.wal_forces += 1

    def saga_do(self, tx_id: str, delta: int) -> bool:
        if tx_id in self.applied_txs:
            return True  # Idempotent retry
        if self.fail_on_prepare or self.balance + delta < 0:
            return False
        self.balance += delta
        self.applied_txs.add(tx_id)
        return True

    def saga_compensate(self, tx_id: str, delta: int) -> bool:
        if tx_id not in self.applied_txs or tx_id in self.compensated_txs:
            return True  # Idempotent & never compensate un-applied step
        self.balance -= delta
        self.compensated_txs.add(tx_id)
        return True


def run_2pc(participants: list[Participant], tx_id: str, deltas: list[int], coord_crash_after_prepare: bool = False, presumed_abort: bool = True) -> dict:
    votes = []
    for p, d in zip(participants, deltas):
        votes.append(p.prepare(tx_id, d))
    if all(votes):
        if coord_crash_after_prepare:
            # All participants remain BLOCKED holding locks in uncertain PREPARED state!
            return {
                "protocol": "2PC-PA" if presumed_abort else "2PC-Classic",
                "outcome": "BLOCKED_UNCERTAIN",
                "locked_count": sum(1 for p in participants if p.locked),
                "total_wal_forces": sum(p.wal_forces for p in participants),
            }
        for p in participants:
            p.commit()
        return {
            "protocol": "2PC-PA" if presumed_abort else "2PC-Classic",
            "outcome": "COMMITTED",
            "locked_count": sum(1 for p in participants if p.locked),
            "total_wal_forces": sum(p.wal_forces for p in participants),
        }
    for p in participants:
        p.abort(presumed_abort=presumed_abort)
    return {
        "protocol": "2PC-PA" if presumed_abort else "2PC-Classic",
        "outcome": "ABORTED",
        "locked_count": sum(1 for p in participants if p.locked),
        "total_wal_forces": sum(p.wal_forces for p in participants),
    }


def run_saga(participants: list[Participant], tx_id: str, deltas: list[int]) -> dict:
    completed: list[tuple[Participant, int]] = []
    for p, d in zip(participants, deltas):
        ok = p.saga_do(tx_id, d)
        if not ok:
            # Reverse compensation in LIFO order
            for cp, cd in reversed(completed):
                cp.saga_compensate(tx_id, cd)
            return {
                "protocol": "Orchestrated-Saga",
                "outcome": "COMPENSATED",
                "locked_count": 0,
                "compensated_steps": len(completed),
                "balances": [x.balance for x in participants],
            }
        completed.append((p, d))
    return {
        "protocol": "Orchestrated-Saga",
        "outcome": "COMMITTED",
        "locked_count": 0,
        "compensated_steps": 0,
        "balances": [x.balance for x in participants],
    }


def run_suite() -> dict:
    # 1. Coordinator crash blocks 2PC participants
    ps_block = [Participant("inv", 100), Participant("pay", 100), Participant("ship", 100)]
    r_block = run_2pc(ps_block, "tx1", [-10, -20, -5], coord_crash_after_prepare=True)

    # 2. Presumed-Abort saves WAL force writes on abort vs Classic 2PC
    ps_c = [Participant("a", 100), Participant("b", 100, fail_on_prepare=True)]
    r_classic = run_2pc(ps_c, "tx2", [-10, -10], presumed_abort=False)
    ps_pa = [Participant("a", 100), Participant("b", 100, fail_on_prepare=True)]
    r_pa = run_2pc(ps_pa, "tx2", [-10, -10], presumed_abort=True)

    # 3. Saga compensates cleanly without holding locks
    ps_saga = [Participant("inv", 100), Participant("pay", 100), Participant("ship", 100, fail_on_prepare=True)]
    r_saga = run_saga(ps_saga, "tx3", [-15, -25, -5])

    return {
        "2pc_coord_crash": r_block,
        "2pc_classic_abort": r_classic,
        "2pc_presumed_abort": r_pa,
        "saga_compensation": r_saga,
    }


if __name__ == "__main__":
    out_dir = pathlib.Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_suite()
    (out_dir / "tx_metrics.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print("P15 Tx metrics:", res)
