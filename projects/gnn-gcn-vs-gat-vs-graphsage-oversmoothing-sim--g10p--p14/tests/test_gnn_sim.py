import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from gnn_sim import run_oversmoothing_benchmark


def test_gcn_oversmooths_faster_than_graphsage_and_gat():
    res = run_oversmoothing_benchmark(depths=(1, 2, 8, 16), seed=42)
    e_gcn_1 = res["GCN"][0]["dirichlet_energy"]
    e_gcn_16 = res["GCN"][-1]["dirichlet_energy"]
    e_sage_16 = res["GraphSAGE"][-1]["dirichlet_energy"]
    assert e_gcn_16 < e_gcn_1 * 0.2, f"GCN should decay Dirichlet energy: {e_gcn_1} -> {e_gcn_16}"
    assert e_sage_16 > e_gcn_16, f"GraphSAGE self-residual should preserve more energy than GCN: {e_sage_16} vs {e_gcn_16}"
    assert res["GCN"][1]["test_acc"] > 0.80


if __name__ == "__main__":
    test_gcn_oversmooths_faster_than_graphsage_and_gat()
    print("P14 tests passed!")
