import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from retrieval_sim import run_experiment, score_colbert_maxsim, score_biencoder


def test_v2_all_four_methods_and_empty_guards():
    res = run_experiment(n_docs=60, n_queries=30, seed=7)
    assert set(res.keys()) == {"BM25", "Bi-Encoder", "HyDE", "ColBERT-MaxSim"}
    assert res["ColBERT-MaxSim"]["mrr"] > res["Bi-Encoder"]["mrr"]
    assert res["ColBERT-MaxSim"]["mrr"] > res["BM25"]["mrr"]
    # Empty doc/query guard
    assert score_colbert_maxsim(np.ones((2, 4)), [np.zeros((0, 4))])[0] == 0.0
    assert score_biencoder(np.ones((2, 4)), [np.zeros((0, 4))])[0] == 0.0
