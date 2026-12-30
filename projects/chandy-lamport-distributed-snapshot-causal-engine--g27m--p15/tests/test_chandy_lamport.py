import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from chandy_lamport import ChandyLamportNetwork

class TestChandyLamport(unittest.TestCase):
    def test_conservation_with_in_flight_messages_and_concurrent_snapshots(self):
        net = ChandyLamportNetwork(
            {"A": 100, "B": 200, "C": 300},
            [("A", "B"), ("B", "C"), ("C", "A"), ("B", "A"), ("A", "C"), ("C", "B")],
        )
        net.send_transfer("A", "B", 25)
        net.send_transfer("B", "C", 40)
        net.initiate_snapshot("A", "S1")
        net.send_transfer("C", "A", 60)
        net.initiate_snapshot("B", "S2")
        net.deliver_one("A", "B")  # delivers 25 before S1 marker
        net.send_transfer("B", "A", 15)
        net.drain_all()
        s1 = net.snapshot_summary("S1")
        s2 = net.snapshot_summary("S2")
        self.assertTrue(s1["completed"] and s1["conserved"])
        self.assertTrue(s2["completed"] and s2["conserved"])
        self.assertEqual(s1["global_total"], 600)
        self.assertEqual(s2["global_total"], 600)

if __name__ == "__main__":
    unittest.main()
