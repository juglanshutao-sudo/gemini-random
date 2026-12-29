import unittest, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from workbench import EvidenceWorkbench

class TestWorkbench(unittest.TestCase):
    def test_grounded_contradiction_unsupported_verdicts(self):
        wb = EvidenceWorkbench()
        wb.index_folder(pathlib.Path(__file__).resolve().parents[1] / "corpus")
        v1 = wb.verify_claim("Nominal capacity is 4200 mAh between -10C and 65C.")
        v2 = wb.verify_claim("Lab cycling demonstrated 9999 full cycles before 80%.")
        v3 = wb.verify_claim("Quantum teleportation requires zero C++ pointers.")
        self.assertEqual(v1["verdict"], "GROUNDED")
        self.assertEqual(v2["verdict"], "CONTRADICTION")
        self.assertEqual(v3["verdict"], "UNSUPPORTED")

if __name__ == "__main__":
    unittest.main()
