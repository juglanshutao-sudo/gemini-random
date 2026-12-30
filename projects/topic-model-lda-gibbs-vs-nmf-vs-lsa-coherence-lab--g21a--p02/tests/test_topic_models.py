import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from topic_models import generate_dirichlet_corpus, fit_lda_gibbs, fit_nmf_kl, fit_lsa_svd, topic_recovery_cosine


class TestTopicModels(unittest.TestCase):
    def test_topic_recovery_on_sharp_corpus(self):
        X, phi_true, _ = generate_dirichlet_corpus(120, 60, 4, 60, alpha=0.15, beta=0.08, seed=11)
        c_lda = topic_recovery_cosine(phi_true, fit_lda_gibbs(X, 4, iters=30, seed=1))
        c_nmf = topic_recovery_cosine(phi_true, fit_nmf_kl(X, 4, iters=80, seed=1))
        c_lsa = topic_recovery_cosine(phi_true, fit_lsa_svd(X, 4))
        self.assertGreater(c_lda, 0.80)
        self.assertGreater(c_nmf, 0.80)
        self.assertGreater(c_lsa, 0.40)


if __name__ == "__main__":
    unittest.main()
