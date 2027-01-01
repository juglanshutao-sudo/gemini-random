import os
import unittest
from src.engine import b58check_decode, b58check_encode, b58decode, b58encode


class TestBase58Check(unittest.TestCase):
    def test_known_vectors_and_leading_zeros(self):
        self.assertEqual(b58encode(b"Hello World!"), "2NEpo7TZRRrLZSi2U")
        self.assertEqual(b58decode("2NEpo7TZRRrLZSi2U"), b"Hello World!")
        self.assertEqual(b58encode(b"\x00\x00\x00"), "111")
        self.assertEqual(b58decode("111"), b"\x00\x00\x00")
        self.assertEqual(b58encode(b""), "")
        self.assertEqual(b58decode(""), b"")

    def test_bitcoin_genesis_p2pkh_vector(self):
        # Satoshi genesis coinbase pubkey hash -> 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa
        h160 = bytes.fromhex("62e907b15cbf27d5425399ebf6f0fb50ebb88f18")
        addr = b58check_encode(0x00, h160)
        self.assertEqual(addr, "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")
        ver, payload = b58check_decode(addr)
        self.assertEqual(ver, 0x00)
        self.assertEqual(payload, h160)

    def test_rejects_corrupted_checksum_and_bad_chars(self):
        addr = b58check_encode(0x00, os.urandom(20))
        bad_addr = addr[:-1] + ("2" if addr[-1] != "2" else "3")
        with self.assertRaises(ValueError):
            b58check_decode(bad_addr)
        for bad_ch in ("0", "O", "I", "l"):
            with self.assertRaises(ValueError):
                b58decode("123" + bad_ch)


if __name__ == "__main__":
    unittest.main()


class TestBase58V2Regressions(unittest.TestCase):
    def test_empty_payload_max_version_and_validation(self) -> None:
        enc = b58check_encode(0, b"")
        self.assertEqual(b58check_decode(enc), (0, b""))
        enc255 = b58check_encode(0xFF, b"\x01\x02")
        self.assertEqual(b58check_decode(enc255), (0xFF, b"\x01\x02"))
        with self.assertRaises(TypeError):
            b58check_encode(True, b"a")
        with self.assertRaises(ValueError):
            b58check_encode(256, b"a")
        with self.assertRaises(TypeError):
            b58encode("not-bytes")
