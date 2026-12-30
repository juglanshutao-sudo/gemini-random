import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from topic_models import (
    fit_lda_gibbs, fit_lsa_svd, fit_nmf_kl, generate_dirichlet_corpus,
    kl_divergence, match_topics_cosine, topic_pmi_coherence
)


class TestTopicModels(unittest.TestCase):
    def test_topic_recovery_and_stochasticity(self):
        X, phi_true = generate_dirichlet_corpus(150, 60, 4, 60, alpha=0.15, beta=0.08, seed=1)
        phi_lda = fit_lda_gibbs(X, 4, alpha=0.2, beta=0.1, iters=70, burn_in=30, thin=5, seed=1)
        phi_nmf = fit_nmf_kl(X, 4, iters=120, seed=1)
        phi_lsa = fit_lsa_svd(X, 4)
        for phi in (phi_lda, phi_nmf, phi_lsa):
            self.assertTrue(np.allclose(phi.sum(axis=1), 1.0, atol=1e-6))
            self.assertTrue(np.all(phi >= 0.0))
        self.assertGreater(match_topics_cosine(phi_true, phi_lda), 0.85)
        self.assertGreater(match_topics_cosine(phi_true, phi_nmf), 0.85)
        self.assertGreater(match_topics_cosine(phi_true, phi_lsa), 0.65)

    def test_npmi_coherence_distinguishes_correlated_vs_independent(self):
        X = np.zeros((40, 6), dtype=np.int64)
        X[:20, :3] = 5
        X[20:, 3:] = 5
        phi_good = np.array([[1, 1, 1, 0, 0, 0], [0, 0, 0, 1, 1, 1]], dtype=np.float64) / 3.0
        phi_bad = np.array([[1, 0, 0, 1, 0, 0], [0, 1, 0, 0, 1, 0]], dtype=np.float64) / 2.0
        self.assertGreater(topic_pmi_coherence(X, phi_good, top_m=3), topic_pmi_coherence(X, phi_bad, top_m=2))


if __name__ == "__main__":
    unittest.main()
