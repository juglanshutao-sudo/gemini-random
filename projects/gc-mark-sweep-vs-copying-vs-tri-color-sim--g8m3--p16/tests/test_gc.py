import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from gc_sim import CheneyCopyingGC, IncrementalTriColorGC, MarkSweepGC, run_benchmark


def test_v2_ref_validation_and_equal_final_live_objects():
    gc = CheneyCopyingGC(2048)
    r = gc.alloc(64, is_root=True)
    try:
        gc.add_ref(r, 9999)
        raise AssertionError("Expected ValueError")
    except ValueError:
        pass
    res = run_benchmark()
    # After final collection, all 3 collectors must preserve the exact same 20 live objects and 24000 reclaimed bytes!
    assert res["Mark-Sweep-STW"]["live_objects"] == res["Cheney-Copying"]["live_objects"] == res["Incremental-TriColor"]["live_objects"] == 20
    assert res["Mark-Sweep-STW"]["total_reclaimed_bytes"] == res["Cheney-Copying"]["total_reclaimed_bytes"] == 24000
