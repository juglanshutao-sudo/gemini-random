import unittest
from src.core import bech32_encode, bech32_decode, encode_segwit_address, decode_segwit_address


class TestBech32m(unittest.TestCase):
    def test_bip173_and_bip350_official_vectors(self):
        # BIP-173 SegWit v0 mainnet vector
        addr_v0 = "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"
        ver, prog = decode_segwit_address("bc", addr_v0)
        self.assertEqual(ver, 0)
        self.assertEqual(prog.hex(), "751e76e8199196d454941c45d1b3a323f1433bd6")
        self.assertEqual(encode_segwit_address("bc", ver, prog), addr_v0)

        # BIP-350 SegWit v1 (Taproot) mainnet vector
        addr_v1 = "bc1p0xlxvlhemja6c4dqv22uapctqupfhlxm9h8z3k2e72q4k9hcz7vqzk5jj0"
        ver1, prog1 = decode_segwit_address("bc", addr_v1)
        self.assertEqual(ver1, 1)
        self.assertEqual(len(prog1), 32)
        self.assertEqual(encode_segwit_address("bc", ver1, prog1), addr_v1)

    def test_rejects_corrupted_and_wrong_spec(self):
        bad_checksum = "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t5"
        with self.assertRaises(ValueError):
            decode_segwit_address("bc", bad_checksum)
        # Mixed case must fail
        with self.assertRaises(ValueError):
            bech32_decode("Bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4")


    def test_v2_strict_spec_and_case_hrp(self):
        from src.core import create_checksum
        with self.assertRaises(ValueError):
            create_checksum("bc", [0], spec="invalid")
        ver, _ = decode_segwit_address("BC", "BC1QW508D6QEJXTDG4Y5R3ZARVARY0C5XW7KV8F3T4")
        self.assertEqual(ver, 0)

if __name__ == "__main__":
    unittest.main()
