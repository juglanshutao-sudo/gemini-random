import unittest
from pii_redact import redact_text

class TestPiiRedactV3(unittest.TestCase):
    def test_bearer_redacted_and_adjacent_ints_not_merged(self):
        s = "Authorization: Bearer sk_live_51H1234567890abcdef id=12345678 90123452 key=AKIAIOSFODNN7EXAMPLE_extra"
        res = redact_text(s)
        self.assertIn("[REDACTED:BEARER_TOKEN]", res["redacted_text"])
        self.assertIn("[REDACTED:AWS_ACCESS_KEY]", res["redacted_text"])
        self.assertIn("12345678 90123452", res["redacted_text"])
