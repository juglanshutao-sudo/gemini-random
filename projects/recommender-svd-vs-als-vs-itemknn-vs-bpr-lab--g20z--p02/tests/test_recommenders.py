import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from recommenders import generate_implicit_data, fit_puresvd, fit_implicit_als, fit_item_knn, fit_bpr_sgd, fit_popularity, eval_topk


class TestRecommenders(unittest.TestCase):
    def test_all_models_beat_popularity_on_uniform(self):
        train, test = generate_implicit_data(80, 60, rank=6, density=0.12, seed=7, pop_skew=0.0)
        pop_ndcg = eval_topk(fit_popularity(train), train, test)["ndcg10"]
        for fn in (
            lambda r: fit_puresvd(r, rank=6),
            lambda r: fit_implicit_als(r, rank=6, iters=8, seed=1),
            lambda r: fit_item_knn(r, k=15),
            lambda r: fit_bpr_sgd(r, rank=6, epochs=20, seed=1),
        ):
            ev = eval_topk(fn(train), train, test)
            self.assertGreater(ev["ndcg10"], pop_ndcg)


if __name__ == "__main__":
    unittest.main()
