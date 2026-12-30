import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from clocks_sim import VectorClock, HybridLogicalClock, run_causality_benchmark


def test_vector_clock_exact_concurrency():
    v0 = VectorClock(2, 0)
    v1 = VectorClock(2, 1)
    a = v0.local_event()
    b = v1.local_event()
    assert VectorClock.compare(a, b) == "CONCURRENT"
    c = v1.recv(a)
    assert VectorClock.compare(a, c) == "BEFORE"


def test_hlc_monotonicity_under_backward_clock():
    h = HybridLogicalClock()
    t1 = h.local_event(100)
    t2 = h.local_event(80)  # physical clock jumped backwards
    assert t2 > t1
    t3 = h.recv(90, (120, 3))
    assert t3 == (120, 4)


def test_benchmark_runs():
    res = run_causality_benchmark()
    assert res["vc_conflict_recall"] == 1.0
    assert res["true_concurrent_pairs"] > 0


if __name__ == "__main__":
    test_vector_clock_exact_concurrency()
    test_hlc_monotonicity_under_backward_clock()
    test_benchmark_runs()
    print("P15 tests passed!")
