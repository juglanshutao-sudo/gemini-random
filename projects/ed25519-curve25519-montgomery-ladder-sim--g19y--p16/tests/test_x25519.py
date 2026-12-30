import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from x25519 import x25519


class TestX25519RFC7748(unittest.TestCase):
    def test_rfc7748_official_vectors(self):
        # RFC 7748 Section 5.2 Test Vector 1
        k1 = bytes.fromhex("a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4")
        u1 = bytes.fromhex("e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c")
        expected1 = "c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552"
        self.assertEqual(x25519(k1, u1).hex(), expected1)

        # RFC 7748 Section 6.1 Diffie-Hellman key agreement
        basepoint = bytes([9] + [0] * 31)
        alice_priv = bytes.fromhex("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a")
        bob_priv = bytes.fromhex("5dab087e624a8a4b79e17f8b83800ee66f3bb1292618b6fd1c2f8b27ff88e0eb")
        alice_pub = x25519(alice_priv, basepoint)
        bob_pub = x25519(bob_priv, basepoint)
        self.assertEqual(alice_pub.hex(), "8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eba4a98eaa9b4e6a")
        self.assertEqual(bob_pub.hex(), "de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f")
        self.assertEqual(x25519(alice_priv, bob_pub), x25519(bob_priv, alice_pub))
        self.assertEqual(x25519(alice_priv, bob_pub).hex(), "4a5d9d5ba4ce2de1728e3bf480350f25e07e21c947d19e3376f09b3c1e161742")


if __name__ == "__main__":
    unittest.main()
