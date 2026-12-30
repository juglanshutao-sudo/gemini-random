import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from schedulers import generate_workload, simulate_scheduler


def test_all_policies_complete_same_makespan():
    wl = generate_workload("interactive_plus_hogs", seed=0)
    res = [simulate_scheduler(p, wl) for p in ["RR", "MLFQ", "CFS", "EEVDF"]]
    makespans = {r["makespan"] for r in res}
    assert len(makespans) == 1  # Work-conserving conservation law


def test_eevdf_beats_rr_on_latency_sensitive():
    wl = generate_workload("latency_sensitive_slices", seed=0)
    rr = simulate_scheduler("RR", wl)
    eevdf = simulate_scheduler("EEVDF", wl)
    assert eevdf["inter_turn_p99"] < rr["inter_turn_p99"]
    assert eevdf["hog_jain_fairness"] > 0.85


def test_invalid_policy():
    try:
        simulate_scheduler("BAD", generate_workload("interactive_plus_hogs", 0))
        assert False
    except ValueError:
        pass
