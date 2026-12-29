"""Single-Decree & Multi-Paxos Simulator (V2: Acceptor-enforced leases & append-only safety log)."""
from __future__ import annotations

import json
import os
import random
from dataclasses import dataclass, field


@dataclass
class AcceptorState:
    promised_ballot: tuple[int, int] = (0, 0)
    accepted_ballot: tuple[int, int] = (0, 0)
    accepted_value: str | None = None


@dataclass
class PaxosNode:
    node_id: int
    slots: dict[int, AcceptorState] = field(default_factory=dict)
    chosen: dict[int, str] = field(default_factory=dict)
    lease_owner: int | None = None
    lease_ballot: tuple[int, int] = (0, 0)
    lease_until: int = -1

    def slot(self, idx: int) -> AcceptorState:
        return self.slots.setdefault(idx, AcceptorState())

    def on_prepare(self, slot_idx: int, ballot: tuple[int, int], now: int) -> tuple[bool, tuple[int, int], str | None]:
        # Enforce active leader lease at acceptor: reject competing proposers until lease expires!
        if self.lease_owner is not None and now <= self.lease_until and ballot[1] != self.lease_owner:
            return False, self.lease_ballot, None
        st = self.slot(slot_idx)
        if ballot > st.promised_ballot:
            st.promised_ballot = ballot
            return True, st.accepted_ballot, st.accepted_value
        return False, st.promised_ballot, None

    def on_accept(self, slot_idx: int, ballot: tuple[int, int], value: str) -> bool:
        st = self.slot(slot_idx)
        if ballot == st.accepted_ballot and st.accepted_value is not None and st.accepted_value != value:
            return False  # Reject conflicting value at identical ballot
        if ballot >= st.promised_ballot:
            st.promised_ballot = ballot
            st.accepted_ballot = ballot
            st.accepted_value = value
            return True
        return False


class PaxosCluster:
    def __init__(self, n_nodes: int = 5, drop_rate: float = 0.0, seed: int = 0):
        self.nodes = [PaxosNode(i) for i in range(n_nodes)]
        self.quorum = n_nodes // 2 + 1
        self.drop_rate = drop_rate
        self.rng = random.Random(seed)
        self.partition_groups: list[set[int]] = [set(range(n_nodes))]
        self.tick = 0
        self.messages_sent = 0
        self.phase1_rounds = 0
        self.phase2_rounds = 0
        # Append-only decision history: slot -> set of all values ever decided on any node
        self.decision_history: dict[int, set[str]] = {}

    def set_partition(self, groups: list[set[int]]) -> None:
        self.partition_groups = groups

    def can_reach(self, a: int, b: int) -> bool:
        for g in self.partition_groups:
            if a in g and b in g:
                return self.rng.random() >= self.drop_rate
        return False

    def propose_slot(
        self,
        proposer_id: int,
        slot_idx: int,
        proposed_value: str,
        ballot_num: int,
        skip_phase1_if_leased: bool = False,
    ) -> tuple[bool, str | None]:
        self.tick += 1
        ballot = (ballot_num, proposer_id)
        val_to_send = proposed_value

        node_self = self.nodes[proposer_id]
        has_valid_lease = (
            skip_phase1_if_leased
            and node_self.lease_owner == proposer_id
            and node_self.lease_ballot == ballot
            and self.tick <= node_self.lease_until
        )

        if not has_valid_lease:
            self.phase1_rounds += 1
            promises = []
            for node in self.nodes:
                self.messages_sent += 1
                if not self.can_reach(proposer_id, node.node_id):
                    continue
                ok, acc_b, acc_v = node.on_prepare(slot_idx, ballot, self.tick)
                if ok:
                    promises.append((acc_b, acc_v))
            if len(promises) < self.quorum:
                return False, None
            non_null = [p for p in promises if p[1] is not None]
            if non_null:
                non_null.sort(key=lambda x: x[0], reverse=True)
                val_to_send = non_null[0][1]

        self.phase2_rounds += 1
        accepts = 0
        for node in self.nodes:
            self.messages_sent += 1
            if not self.can_reach(proposer_id, node.node_id):
                continue
            if node.on_accept(slot_idx, ballot, val_to_send):
                accepts += 1

        if accepts >= self.quorum:
            self.decision_history.setdefault(slot_idx, set()).add(val_to_send)
            for node in self.nodes:
                if self.can_reach(proposer_id, node.node_id):
                    node.chosen[slot_idx] = val_to_send
            return True, val_to_send
        return False, None

    def grant_leader_lease(self, leader_id: int, duration: int = 10, ballot_num: int = 1) -> bool:
        """Acquire a non-overlapping quorum leader lease bound to a specific ballot."""
        ballot = (ballot_num, leader_id)
        eligible = []
        for node in self.nodes:
            if not self.can_reach(leader_id, node.node_id):
                continue
            # Reject overlapping lease if another leader's lease is still active
            if node.lease_owner is not None and node.lease_owner != leader_id and self.tick <= node.lease_until:
                continue
            eligible.append(node)
        if len(eligible) < self.quorum:
            return False
        for node in eligible:
            node.lease_owner = leader_id
            node.lease_ballot = ballot
            node.lease_until = self.tick + duration
        return True

    def verify_safety_agreement(self) -> bool:
        """Append-only safety invariant: at most 1 distinct value may EVER be decided per slot."""
        return all(len(vals) <= 1 for vals in self.decision_history.values())


def run_demo() -> dict:
    c1 = PaxosCluster(n_nodes=5, drop_rate=0.10, seed=7)
    decided_vals = []
    for slot in range(1, 11):
        b = 1
        for attempt in range(30):
            pid = attempt % 2
            ok, val = c1.propose_slot(pid, slot, f"cmd-{slot}-p{pid}", ballot_num=b)
            b += 1
            if ok:
                decided_vals.append(val)
                break
    c2 = PaxosCluster(n_nodes=5, drop_rate=0.0, seed=7)
    c2.grant_leader_lease(0, duration=20, ballot_num=1)
    for slot in range(1, 11):
        c2.propose_slot(0, slot, f"fast-{slot}", ballot_num=1, skip_phase1_if_leased=True)

    summary = {
        "dueling_slots_decided": len(decided_vals),
        "dueling_messages": c1.messages_sent,
        "dueling_safety_ok": c1.verify_safety_agreement(),
        "multipaxos_phase1_rounds": c2.phase1_rounds,
        "multipaxos_phase2_rounds": c2.phase2_rounds,
        "multipaxos_messages": c2.messages_sent,
        "multipaxos_safety_ok": c2.verify_safety_agreement(),
    }
    res_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")
    os.makedirs(res_dir, exist_ok=True)
    with open(os.path.join(res_dir, "paxos_metrics.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
