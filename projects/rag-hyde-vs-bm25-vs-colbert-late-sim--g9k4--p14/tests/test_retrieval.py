import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from retrieval_sim import run_experiment


def test_colbert_beats_biencoder_and_bm25():
    res = run_experiment(n_docs=60, n_queries=30, seed=7)
    assert res["ColBERT-MaxSim"]["mrr"] > res["Bi-Encoder"]["mrr"]
    assert res["ColBERT-MaxSim"]["mrr"] > res["BM25"]["mrr"]
    assert res["ColBERT-MaxSim"]["recall_at_3"] > 0.85
