import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from tx_sim import Participant, run_2pc, run_saga, run_suite


def test_2pc_blocking_and_presumed_abort():
    res = run_suite()
    assert res["2pc_coord_crash"]["outcome"] == "BLOCKED_UNCERTAIN"
    assert res["2pc_coord_crash"]["locked_count"] == 3
    assert res["2pc_presumed_abort"]["total_wal_forces"] < res["2pc_classic_abort"]["total_wal_forces"]


def test_saga_compensation_and_idempotency():
    ps = [Participant("a", 100), Participant("b", 100), Participant("c", 100, fail_on_prepare=True)]
    r = run_saga(ps, "tx_idem", [-30, -20, -10])
    assert r["outcome"] == "COMPENSATED"
    assert [p.balance for p in ps] == [100, 100, 100]
    # Re-running compensation is idempotent
    ps[0].saga_compensate("tx_idem", -30)
    assert ps[0].balance == 100
