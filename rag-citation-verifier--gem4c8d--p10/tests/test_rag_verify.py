import unittest
from rag_verify import verify_rag_answer


class TestRagVerifier(unittest.TestCase):
    def test_valid_grounded_answer_passes(self):
        sources = [
            "Acme Corp reported Q4 revenue of 1,420 million dollars with a 18.5% margin.",
            "Headcount grew to 1250 engineers across four regions.",
        ]
        answer = "Acme Corp posted 1,420 million dollars in Q4 revenue with an 18.5% margin [1]. Engineering headcount reached 1250 [2]."
        rep = verify_rag_answer(answer, sources)
        self.assertEqual(rep["status"], "PASS")
        self.assertEqual(rep["groundedness_rate"], 1.0)

    def test_catches_sign_flip_percent_mismatch_and_comma_numbers(self):
        # 1. Sign flip
        r1 = verify_rag_answer("Loss was -5.2% [1].", ["Loss was 5.2% in Q3."])
        self.assertEqual(r1["status"], "FAIL")
        self.assertIn("UNSUPPORTED_NUMBER", {i["kind"] for i in r1["issues"]})
        # 2. Percentage unit mismatch
        r2 = verify_rag_answer("Growth was 10% [1].", ["Growth was 10 points."])
        self.assertEqual(r2["status"], "FAIL")
        # 3. Comma-separated number mismatch
        r3 = verify_rag_answer("Revenue hit 1,000,000 [1].", ["Revenue hit 1,500,000."])
        self.assertEqual(r3["status"], "FAIL")

    def test_catches_hallucinated_number_invalid_id_and_uncited_claim(self):
        sources = ["Latency dropped by 35% after caching."]
        answer = "Latency dropped by 90% after caching [1]. Memory fell [5]. The company went bankrupt."
        rep = verify_rag_answer(answer, sources)
        self.assertEqual(rep["status"], "FAIL")
        kinds = {i["kind"] for i in rep["issues"]}
        self.assertIn("UNSUPPORTED_NUMBER", kinds)
        self.assertIn("INVALID_CITATION_ID", kinds)
        self.assertIn("UNCITED_CLAIM", kinds)
        self.assertEqual(rep["supported"], 0)
        self.assertEqual(rep["uncited"], 1)


if __name__ == "__main__":
    unittest.main()
