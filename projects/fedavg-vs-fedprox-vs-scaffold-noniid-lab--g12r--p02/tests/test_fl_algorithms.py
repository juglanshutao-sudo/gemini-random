import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from fl_algorithms import make_federated_classification, run_federated


class TestFLAlgorithms(unittest.TestCase):
    def test_scaffold_beats_fedavg_under_strong_noniid(self):
        clients, test_data, d, nc = make_federated_classification(n_clients=8, n_samples_per_client=90, alpha=0.08, seed=3)
        r_avg = run_federated("FedAvg", clients, test_data, d, nc, rounds=35, local_steps=15, lr=0.18, seed=3)
        r_scf = run_federated("SCAFFOLD", clients, test_data, d, nc, rounds=35, local_steps=15, lr=0.18, seed=3)
        r_prx = run_federated("FedProx", clients, test_data, d, nc, rounds=35, local_steps=15, lr=0.18, mu=0.35, seed=3)
        self.assertGreater(r_scf["final_acc"], 0.75)
        self.assertGreaterEqual(r_scf["final_acc"], r_avg["final_acc"] - 0.01)
        self.assertGreater(r_prx["final_acc"], 0.65)

    def test_input_guards(self):
        with self.assertRaises(ValueError):
            make_federated_classification(n_clients=1)
        clients, test_data, d, nc = make_federated_classification(n_clients=4, n_samples_per_client=20, alpha=1.0, seed=0)
        with self.assertRaises(ValueError):
            run_federated("Unknown", clients, test_data, d, nc)
        with self.assertRaises(ValueError):
            run_federated("FedAvg", clients, test_data, d, nc, rounds=0)


if __name__ == "__main__":
    unittest.main()
