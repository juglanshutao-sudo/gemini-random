import unittest
from pii_redact import redact_text

class TestPiiRedact(unittest.TestCase):
    def test_redacts_secrets_and_luhn_cc_but_skips_invalid_cc(self):
        sample = "user=alice@example.com ip=10.20.30.40 aws=AKIAIOSFODNN7EXAMPLE cc=4532-0151-1283-0366 badcc=1234-5678-9012-3456"
        res = redact_text(sample, salt="test-salt")
        self.assertIn("[REDACTED:EMAIL:", res["redacted_text"])
        self.assertIn("[REDACTED:IPV4:", res["redacted_text"])
        self.assertIn("[REDACTED:AWS_ACCESS_KEY:", res["redacted_text"])
        self.assertIn("[REDACTED:CREDIT_CARD:", res["redacted_text"])
        self.assertIn("1234-5678-9012-3456", res["redacted_text"])
        # Deterministic pseudonymization check
        res2 = redact_text(sample, salt="test-salt")
        self.assertEqual(res["redacted_text"], res2["redacted_text"])
