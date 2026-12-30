import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from clocks_sim import VectorClock, HybridLogicalClock, run_causality_benchmark


def test_vector_clock_guards_and_concurrency():
    v0, v1 = VectorClock(2, 0), VectorClock(2, 1)
    a, b = v0.local_event(), v1.local_event()
    assert VectorClock.compare(a, b) == "CONCURRENT"
    assert VectorClock.compare(a, v1.recv(a)) == "BEFORE"
    try:
        VectorClock.compare((1, 0), (1, 0, 0))
        assert False, "Should reject mismatched lengths"
    except ValueError:
        pass


def test_hlc_and_arbitrary_nodes():
    h = HybridLogicalClock()
    t1 = h.local_event(100)
    t2 = h.local_event(80)
    assert t2 > t1
    for n in (2, 4, 6):
        res = run_causality_benchmark(n)
        assert res["vc_conflict_recall"] == 1.0
        assert res["hlc_max_drift_from_pt"] <= 40


if __name__ == "__main__":
    test_vector_clock_guards_and_concurrency()
    test_hlc_and_arbitrary_nodes()
    print("P15 V2 tests passed!")
