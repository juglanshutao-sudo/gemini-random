import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from gc_sim import CheneyCopyingGC, IncrementalTriColorGC, MarkSweepGC


def test_all_collectors_reclaim_cycles_and_preserve_live_graph():
    for gc in (MarkSweepGC(2048), CheneyCopyingGC(2048), IncrementalTriColorGC(2048, step_budget=2)):
        root = gc.alloc(64, is_root=True)
        live_child = gc.alloc(64, is_root=False)
        gc.add_ref(root, live_child)
        # Unreachable cycle
        c1 = gc.alloc(64, is_root=False)
        c2 = gc.alloc(64, is_root=False)
        gc.add_ref(c1, c2)
        gc.add_ref(c2, c1)
        if isinstance(gc, IncrementalTriColorGC):
            gc.finish_cycle()
        else:
            gc.collect()
        assert root in gc.objects and live_child in gc.objects
        assert c1 not in gc.objects and c2 not in gc.objects


def test_dijkstra_write_barrier_prevents_lost_object():
    gc = IncrementalTriColorGC(4096, step_budget=1, use_write_barrier=True)
    r1 = gc.alloc(64, is_root=True)
    r2 = gc.alloc(64, is_root=True)
    w = gc.alloc(64, is_root=False)
    gc.add_ref(r2, w)
    gc._start_marking()
    # Mark r1 black while w is still white
    gc._mark_step(1)
    # Mutator moves pointer to w from r2 into black r1 and drops r2->w
    gc.add_ref(r1, w)
    gc.objects[r2].refs.clear()
    gc.finish_cycle()
    assert w in gc.objects, "Write barrier must preserve w!"
