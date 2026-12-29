import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from paxos_sim import PaxosCluster


def test_split_brain_partition_preserves_agreement():
    c = PaxosCluster(n_nodes=5, drop_rate=0.0, seed=1)
    # Partition: {0,1,2} majority vs {3,4} minority
    c.set_partition([{0, 1, 2}, {3, 4}])
    ok_min, _ = c.propose_slot(3, 1, "minority-val", ballot_num=1)
    assert not ok_min
    ok_maj, v_maj = c.propose_slot(0, 1, "majority-val", ballot_num=2)
    assert ok_maj and v_maj == "majority-val"

    # Heal partition; node 3 tries higher ballot with a different value -> MUST adopt majority-val
    c.set_partition([{0, 1, 2, 3, 4}])
    ok_heal, v_heal = c.propose_slot(3, 1, "conflicting-val", ballot_num=5)
    assert ok_heal and v_heal == "majority-val"
    assert c.verify_safety_agreement()


def test_multipaxos_lease_skips_phase1_and_halves_messages():
    c = PaxosCluster(n_nodes=5, drop_rate=0.0, seed=2)
    assert c.grant_leader_lease(0, duration=15)
    for slot in range(1, 6):
        ok, _ = c.propose_slot(0, slot, f"v{slot}", ballot_num=1, skip_phase1_if_leased=True)
        assert ok
    assert c.phase1_rounds == 0
    assert c.phase2_rounds == 5
    assert c.verify_safety_agreement()
