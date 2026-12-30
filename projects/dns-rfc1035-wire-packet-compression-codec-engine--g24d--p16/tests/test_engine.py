import unittest
from src.engine import (
    DNSPacket, DNSHeader, DNSQuestion, DNSResourceRecord,
    TYPE_A, TYPE_AAAA, TYPE_CNAME, TYPE_MX, TYPE_TXT, CLASS_IN,
    encode_packet, decode_packet, decode_domain_name
)


class TestDNSCodec(unittest.TestCase):
    def test_roundtrip_and_compression_savings(self):
        pkt = DNSPacket(
            header=DNSHeader(txid=0xBEEF, flags=0x8180),
            questions=[DNSQuestion("api.prod.example.com", TYPE_A, CLASS_IN)],
            answers=[
                DNSResourceRecord("api.prod.example.com", TYPE_CNAME, CLASS_IN, 300, "lb01.prod.example.com"),
                DNSResourceRecord("lb01.prod.example.com", TYPE_A, CLASS_IN, 60, "203.0.113.42"),
                DNSResourceRecord("lb01.prod.example.com", TYPE_AAAA, CLASS_IN, 60, "2001:db8::42"),
                DNSResourceRecord("prod.example.com", TYPE_MX, CLASS_IN, 600, "10 mail.prod.example.com"),
                DNSResourceRecord("prod.example.com", TYPE_TXT, CLASS_IN, 600, "v=spf1 -all"),
            ],
        )
        wire_comp = encode_packet(pkt, compress=True)
        wire_raw = encode_packet(pkt, compress=False)
        self.assertLess(len(wire_comp), len(wire_raw))
        dec = decode_packet(wire_comp)
        self.assertEqual(dec.header.txid, 0xBEEF)
        self.assertEqual(dec.questions[0].qname, "api.prod.example.com")
        self.assertEqual(dec.answers[0].rdata_value, "lb01.prod.example.com")
        self.assertEqual(dec.answers[1].rdata_value, "203.0.113.42")
        self.assertEqual(dec.answers[2].rdata_value, "2001:db8::42")
        self.assertEqual(dec.answers[3].rdata_value, "10 mail.prod.example.com")
        self.assertEqual(dec.answers[4].rdata_value, "v=spf1 -all")

    def test_pointer_loop_rejected(self):
        # Self-referencing compression pointer at offset 0 -> 0xC000
        bad = b"\xc0\x00"
        with self.assertRaises(ValueError):
            decode_domain_name(bad, 0)


    def test_multichunk_txt_and_forward_pointer(self):
        long_txt = "A" * 300
        pkt = DNSPacket(
            header=DNSHeader(txid=0x1234, flags=0x8180),
            answers=[DNSResourceRecord("txt.example.com", TYPE_TXT, CLASS_IN, 60, long_txt)],
        )
        wire = encode_packet(pkt, compress=True)
        dec = decode_packet(wire)
        self.assertEqual(dec.answers[0].rdata_value, long_txt)
        with self.assertRaises(ValueError):
            decode_domain_name(b"\xc0\x02\x03foo\x00", 0)

if __name__ == "__main__":
    unittest.main()
