import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import claim_tracer

class TestClaimTracer(unittest.TestCase):
    def test_supported_contradicted_unsupported(self):
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "spec.md"), "w") as f:
                f.write("The Apollo reactor runs at 450 MW thermal output. Cooling loops require 12 bar helium pressure.")
            draft = (
                "The Apollo reactor runs at 450 MW thermal output. "
                "Cooling loops require 99 bar helium pressure. "
                "Quantum purple elephants orbit Jupiter every Tuesday."
            )
            rep = claim_tracer.audit_draft(td, draft)
            verdicts = [c["verdict"] for c in rep["claims"]]
            self.assertEqual(verdicts[0], "SUPPORTED")
            self.assertEqual(verdicts[1], "CONTRADICTED")
            self.assertEqual(verdicts[2], "UNSUPPORTED")

if __name__ == "__main__":
    unittest.main()
