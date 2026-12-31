import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from mqtt5 import PublishPacket, TopicTrie, decode_publish, decode_varint, encode_publish, encode_varint


class TestMQTT5(unittest.TestCase):
    def test_publish_roundtrip_duplicate_user_props_and_std_props(self):
        pkt = PublishPacket(
            topic="sensors/tokyo/temp", payload=b'{"c":22.5}', qos=1, packet_id=42,
            user_properties=[("trace", "abc123"), ("trace", "def456")],
            content_type="application/json", message_expiry_interval=60,
        )
        raw = encode_publish(pkt)
        dec = decode_publish(raw)
        self.assertEqual(dec.topic, pkt.topic)
        self.assertEqual(dec.payload, pkt.payload)
        self.assertEqual(dec.packet_id, 42)
        self.assertEqual(dec.user_properties, [("trace", "abc123"), ("trace", "def456")])
        self.assertEqual(dec.content_type, "application/json")
        self.assertEqual(dec.message_expiry_interval, 60)

    def test_malformed_packets_rejected(self):
        # QoS=3 reserved
        with self.assertRaises(ValueError):
            decode_publish(bytes([0x36, 0x06, 0x00, 0x01, ord("a"), 0x00, 0x01, 0x00]))
        # QoS=0 with DUP=1
        with self.assertRaises(ValueError):
            encode_publish(PublishPacket(topic="a/b", payload=b"", qos=0, dup=True))
        # Empty topic & wildcard in PUBLISH
        with self.assertRaises(ValueError):
            encode_publish(PublishPacket(topic="", payload=b"hi"))
        with self.assertRaises(ValueError):
            encode_publish(PublishPacket(topic="a/+/b", payload=b"hi"))
        # Non-canonical varint
        with self.assertRaises(ValueError):
            decode_varint(bytes([0x80, 0x00]))

    def test_topic_trie_wildcards_and_sys_isolation(self):
        trie = TopicTrie()
        trie.subscribe("sensors/+/temp", "c1")
        trie.subscribe("sensors/#", "c2")
        trie.subscribe("#", "c_all")
        self.assertEqual(trie.match("sensors/tokyo/temp"), {"c1", "c2", "c_all"})
        self.assertEqual(trie.match("$SYS/broker/load"), set())
        with self.assertRaises(ValueError):
            trie.subscribe("", "c_empty")


if __name__ == "__main__":
    unittest.main()
