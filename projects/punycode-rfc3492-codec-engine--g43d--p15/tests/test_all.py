import unittest
from src.core import punycode_encode, punycode_decode, encode_idna_domain


class TestPunycodeRFC3492(unittest.TestCase):
    def test_rfc3492_official_vectors(self):
        # Cross-checked against Python stdlib encodings.punycode & RFC 3492 Section 7.1
        samples = [
            "bücher",
            "münchen",
            "日本語",
            "東京",
            "почемужеонинеговорятпорусски",
            "3年B組金八先生",
            "-> $1.00 <-",
        ]
        for s in samples:
            enc = punycode_encode(s)
            stdlib_enc = s.encode("punycode").decode("ascii")
            self.assertEqual(enc, stdlib_enc, f"mismatch on {s!r}")
            self.assertEqual(punycode_decode(enc), s)

    def test_idna_domain(self):
        self.assertEqual(encode_idna_domain("bücher.example"), "xn--bcher-kva.example")
        self.assertEqual(encode_idna_domain("東京.jp"), "xn--1lqs71d.jp")

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            punycode_decode("non-ascii-é")
        with self.assertRaises(ValueError):
            punycode_decode("abc-!!!")


    def test_v2_ascii_empty_and_length_guards(self):
        self.assertEqual(punycode_encode(""), "")
        self.assertEqual(punycode_decode(""), "")
        self.assertEqual(punycode_encode("abc"), "abc-")
        self.assertEqual(punycode_decode("abc-"), "abc")
        with self.assertRaises(ValueError):
            encode_idna_domain("a" * 64 + ".com")

if __name__ == "__main__":
    unittest.main()
