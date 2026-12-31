import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from mqtt5 import PublishPacket, encode_publish, decode_publish, TopicTrie, encode_varint, decode_varint


class TestMQTT5(unittest.TestCase):
    def test_varint_boundaries(self):
        for v in (0, 127, 128, 16383, 16384, 2097151, 268435455):
            enc = encode_varint(v)
            dec, end = decode_varint(enc)
            self.assertEqual(dec, v)
            self.assertEqual(end, len(enc))

    def test_publish_roundtrip_with_user_props(self):
        pkt = PublishPacket(topic="sensors/tokyo/temp", payload=b"23.4", qos=1, retain=True,
                            packet_id=42, user_properties={"unit": "C", "site": "bunkyo"})
        raw = encode_publish(pkt)
        dec = decode_publish(raw)
        self.assertEqual(dec, pkt)

    def test_topic_trie_wildcards_and_sys_isolation(self):
        trie = TopicTrie()
        trie.subscribe("sensors/+/temp", "c1")
        trie.subscribe("sensors/#", "c2")
        trie.subscribe("#", "c_all")
        self.assertEqual(trie.match("sensors/room1/temp"), {"c1", "c2", "c_all"})
        self.assertEqual(trie.match("$SYS/broker/load"), set())


if __name__ == "__main__":
    unittest.main()
