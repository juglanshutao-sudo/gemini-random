import unittest
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from fl_algorithms import make_noniid_classification, run_federated


class TestFLAlgorithms(unittest.TestCase):
    def test_disjoint_client_shards_and_partial_participation(self):
        clients, X_tr, _, X_te, y_te = make_noniid_classification(n_samples=1000, n_clients=10, alpha=0.05, seed=1)
        self.assertEqual(sum(len(c[0]) for c in clients), len(X_tr))
        res_avg = run_federated(clients, X_te, y_te, "fedavg", rounds=25, local_steps=10, lr=0.12, participation_frac=0.4, seed=1)
        res_scf = run_federated(clients, X_te, y_te, "scaffold", rounds=25, local_steps=10, lr=0.12, participation_frac=0.4, seed=1)
        self.assertGreater(res_scf["final_acc"], 0.45)
        self.assertGreater(res_scf["comm_floats"], res_avg["comm_floats"])

    def test_validation_guards(self):
        with self.assertRaises(ValueError):
            run_federated([], np.ones((2, 3)), np.zeros(2, dtype=int))
        with self.assertRaises(ValueError):
            run_federated([(np.ones((2, 3)), np.zeros(2, dtype=int))], np.ones((2, 3)), np.zeros(2, dtype=int), participation_frac=0.0)


if __name__ == "__main__":
    unittest.main()
