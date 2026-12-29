import random
import unittest
from rga_crdt import RGAReplica


class TestRGACRDT(unittest.TestCase):
    def test_empty_doc_insert_pos_gt_zero_and_del_before_ins(self):
        r0 = RGAReplica("R0")
        r1 = RGAReplica("R1")
        op_ins = r0.local_insert(5, "A")
        op_del = r0.local_delete(0)
        self.assertEqual(r0.text(), "")
        # Deliver delete BEFORE insert on r1
        r1.apply(op_del)
        r1.apply(op_ins)
        self.assertEqual(r1.text(), "")

    def test_non_causal_global_shuffle_convergence_5_replicas(self):
        for seed in range(1, 8):
            rng = random.Random(seed)
            replicas = [RGAReplica(f"R{i}") for i in range(5)]
            all_ops = []
            for r in replicas:
                for _ in range(18):
                    cur_len = len(r.text())
                    if cur_len > 0 and rng.random() < 0.25:
                        op = r.local_delete(rng.randrange(cur_len))
                        if op:
                            all_ops.append(op)
                    else:
                        pos = rng.randrange(cur_len + 1)
                        ch = rng.choice("abcdefxyz")
                        all_ops.append(r.local_insert(pos, ch))
            # Deliver ALL ops in globally shuffled non-causal order to every replica
            for r in replicas:
                shuffled = list(all_ops)
                rng.shuffle(shuffled)
                for op in shuffled:
                    r.apply(op)
            texts = {r.text() for r in replicas}
            self.assertEqual(len(texts), 1, f"Seed {seed} diverged under non-causal delivery: {texts}")
            for r in replicas:
                self.assertEqual(r.pending_inserts, {})


if __name__ == "__main__":
    unittest.main()
