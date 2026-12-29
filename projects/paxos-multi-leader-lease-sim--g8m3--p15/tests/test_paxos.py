import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from paxos_sim import PaxosCluster


def test_v2_acceptor_lease_blocks_split_brain_and_overlapping_leases():
    c = PaxosCluster(n_nodes=5, drop_rate=0.0, seed=1)
    assert c.grant_leader_lease(0, duration=10, ballot_num=1)
    # Overlapping lease for node 1 must be rejected
    assert not c.grant_leader_lease(1, duration=10, ballot_num=2)

    # Partition {0,1} vs {2,3,4}: while lease active, node 2 CANNOT steal slot 1!
    c.set_partition([{0, 1}, {2, 3, 4}])
    ok2, _ = c.propose_slot(2, 1, "majority-val", ballot_num=2)
    assert not ok2

    # Advance past lease expiration; now node 2 can safely decide, and healed node 0 must adopt it
    c.tick += 15
    ok2b, v2 = c.propose_slot(2, 1, "majority-val", ballot_num=3)
    assert ok2b and v2 == "majority-val"
    c.set_partition([{0, 1, 2, 3, 4}])
    ok0, v0 = c.propose_slot(0, 1, "stale-val", ballot_num=4, skip_phase1_if_leased=True)
    assert ok0 and v0 == "majority-val"
    assert c.verify_safety_agreement()
