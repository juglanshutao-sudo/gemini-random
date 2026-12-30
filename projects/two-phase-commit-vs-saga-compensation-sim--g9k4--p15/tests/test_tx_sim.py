import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from tx_sim import Participant, run_2pc, run_saga, run_suite


def test_v2_2pc_lock_isolation_and_commit():
    p = Participant("a", 100)
    assert p.prepare("tx1", -20) is True
    assert p.prepare("tx2", -50) is False  # Cannot clobber tx1 lock!
    assert p.commit("tx2") is False
    assert p.commit("tx1") is True and p.balance == 80


def test_v2_saga_tombstone_and_suite():
    p = Participant("a", 100)
    assert p.saga_compensate("late_tx", -20) is True
    assert p.saga_do("late_tx", -20) is False  # Anti-suspension tombstone blocks late do!
    res = run_suite()
    assert res["2pc_coord_crash"]["locked_count"] == 3
    assert res["2pc_presumed_abort"]["total_wal_forces"] < res["2pc_classic_abort"]["total_wal_forces"]
    assert res["saga_compensation"]["balances"] == [100, 100, 100]
