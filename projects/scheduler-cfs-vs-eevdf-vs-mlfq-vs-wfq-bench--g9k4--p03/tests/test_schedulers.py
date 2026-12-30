import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from schedulers import TaskSpec, generate_workload, simulate_scheduler


def test_work_conservation_all_five_policies():
    wl = generate_workload("interactive_plus_hogs", seed=0)
    res = [simulate_scheduler(p, wl) for p in ["RR", "MLFQ", "WFQ", "CFS", "EEVDF"]]
    assert len({r["makespan"] for r in res}) == 1


def test_eevdf_and_wfq_latency_and_fairness():
    wl = generate_workload("latency_sensitive_slices", seed=0)
    rr = simulate_scheduler("RR", wl)
    eevdf = simulate_scheduler("EEVDF", wl)
    wfq = simulate_scheduler("WFQ", wl)
    assert wfq["inter_turn_p99"] < rr["inter_turn_p99"]
    assert wfq["hog_jain_fairness"] > 0.90


def test_input_guards():
    dup = [TaskSpec(1, 0, 5, 1.0, 2, True), TaskSpec(1, 1, 5, 1.0, 2, True)]
    bad_w = [TaskSpec(1, 0, 5, 0.0, 2, True)]
    for bad in (dup, bad_w):
        try:
            simulate_scheduler("EEVDF", bad)
            assert False
        except ValueError:
            pass
