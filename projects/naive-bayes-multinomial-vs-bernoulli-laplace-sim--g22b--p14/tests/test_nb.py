import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from naive_bayes import BernoulliNB, MultinomialNB


class TestNaiveBayes(unittest.TestCase):
    def test_multinomial_and_bernoulli_accuracy(self):
        rng = np.random.default_rng(7)
        p0 = np.array([0.4, 0.3, 0.2, 0.05, 0.03, 0.02])
        p1 = np.array([0.02, 0.03, 0.05, 0.2, 0.3, 0.4])
        X = np.vstack([rng.multinomial(20, p0, size=60), rng.multinomial(20, p1, size=60)])
        y = np.array([0] * 60 + [1] * 60)
        mnb = MultinomialNB(alpha=1.0).fit(X, y)
        bnb = BernoulliNB(alpha=1.0).fit(X, y)
        self.assertGreater(float(np.mean(mnb.predict(X) == y)), 0.95)
        self.assertGreater(float(np.mean(bnb.predict(X) == y)), 0.90)


if __name__ == "__main__":
    unittest.main()
