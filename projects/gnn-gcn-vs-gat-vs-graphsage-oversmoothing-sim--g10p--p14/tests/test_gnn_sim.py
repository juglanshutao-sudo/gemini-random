import math
import pathlib
import sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from gnn_sim import run_oversmoothing_benchmark, propagate_gat, dirichlet_energy


def test_oversmoothing_and_guards():
    res = run_oversmoothing_benchmark(depths=(1, 2, 8, 16), seed=42)
    assert res["GCN"][-1]["dirichlet_energy"] < res["GCN"][0]["dirichlet_energy"] * 0.2
    assert res["GraphSAGE"][-1]["dirichlet_energy"] > res["GCN"][-1]["dirichlet_energy"]
    assert res["GCN"][1]["test_acc"] > 0.80
    assert math.isnan(dirichlet_energy(np.zeros((4, 4)), np.ones((4, 2))))
    try:
        propagate_gat(np.eye(4), np.ones((4, 2)), 1, temp=0.0)
        assert False, "Should reject temp <= 0"
    except ValueError:
        pass


if __name__ == "__main__":
    test_oversmoothing_and_guards()
    print("P14 V2 tests passed!")
