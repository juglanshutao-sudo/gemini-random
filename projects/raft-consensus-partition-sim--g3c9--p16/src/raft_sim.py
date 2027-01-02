#!/usr/bin/env python3
"""Deterministic Discrete-Event Raft Consensus Simulator (PreVote + Figure 8 + Partitions)."""
from __future__ import annotations
import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class LogEntry:
    term: int
    cmd: str


@dataclass
class RaftNode:
    node_id: int
    peers: List[int]
    rng: random.Random
    current_term: int = 0
    voted_for: Optional[int] = None
    log: List[LogEntry] = field(default_factory=list)
    commit_index: int = 0
    state: str = "FOLLOWER"  # FOLLOWER | CANDIDATE | LEADER
    election_deadline: int = 0
    next_index: Dict[int, int] = field(default_factory=dict)
    match_index: Dict[int, int] = field(default_factory=dict)
    alive: bool = True
    last_heartbeat: int = -1000

    def __post_init__(self):
        self.reset_election_timer(0)

    def reset_election_timer(self, now: int):
        self.election_deadline = now + self.rng.randint(12, 24)

    def last_log_index(self) -> int:
        return len(self.log)

    def last_log_term(self) -> int:
        return self.log[-1].term if self.log else 0

    def is_log_up_to_date(self, cand_last_idx: int, cand_last_term: int) -> bool:
        my_t = self.last_log_term()
        if cand_last_term != my_t:
            return cand_last_term > my_t
        return cand_last_idx >= self.last_log_index()


class RaftCluster:
    def __init__(self, n_nodes: int = 5, seed: int = 42, use_prevote: bool = True):
        self.n = n_nodes
        self.use_prevote = use_prevote
        self.nodes: Dict[int, RaftNode] = {
            i: RaftNode(i, [p for p in range(n_nodes) if p != i], random.Random(seed + i * 17))
            for i in range(n_nodes)
        }
        self.tick = 0
        self.partitions: List[Set[int]] = [set(range(n_nodes))]
        self.leaders_by_term: Dict[int, Set[int]] = {}

    def can_communicate(self, a: int, b: int) -> bool:
        if not (self.nodes[a].alive and self.nodes[b].alive):
            return False
        for grp in self.partitions:
            if a in grp and b in grp:
                return True
        return False

    def set_partition(self, groups: List[Set[int]]):
        self.partitions = groups

    def heal_partition(self):
        self.partitions = [set(range(self.n))]

    def _run_election(self, cand: RaftNode):
        quorum = self.n // 2 + 1
        # PreVote phase prevents isolated minority from inflating term
        if self.use_prevote:
            pre_votes = 1
            for pid in cand.peers:
                if not self.can_communicate(cand.node_id, pid):
                    continue
                peer = self.nodes[pid]
                if (self.tick - peer.last_heartbeat) >= 12 and (cand.current_term + 1) >= peer.current_term and peer.is_log_up_to_date(cand.last_log_index(), cand.last_log_term()):
                    pre_votes += 1
            if pre_votes < quorum:
                cand.reset_election_timer(self.tick)
                return

        cand.current_term += 1
        cand.state = "CANDIDATE"
        cand.voted_for = cand.node_id
        cand.reset_election_timer(self.tick)
        votes = 1

        for pid in cand.peers:
            if not self.can_communicate(cand.node_id, pid):
                continue
            peer = self.nodes[pid]
            if peer.current_term > cand.current_term:
                cand.current_term = peer.current_term
                cand.state = "FOLLOWER"
                cand.voted_for = None
                return
            if cand.current_term > peer.current_term:
                peer.current_term = cand.current_term
                peer.state = "FOLLOWER"
                peer.voted_for = None
            if (peer.voted_for is None or peer.voted_for == cand.node_id) and peer.is_log_up_to_date(cand.last_log_index(), cand.last_log_term()):
                peer.voted_for = cand.node_id
                peer.reset_election_timer(self.tick)
                votes += 1

        if votes >= quorum:
            cand.state = "LEADER"
            self.leaders_by_term.setdefault(cand.current_term, set()).add(cand.node_id)
            for pid in cand.peers:
                cand.next_index[pid] = cand.last_log_index() + 1
                cand.match_index[pid] = 0

    def _replicate(self, leader: RaftNode):
        quorum = self.n // 2 + 1
        acks = 1
        for pid in leader.peers:
            if not self.can_communicate(leader.node_id, pid):
                continue
            peer = self.nodes[pid]
            if peer.current_term > leader.current_term:
                leader.current_term = peer.current_term
                leader.state = "FOLLOWER"
                leader.voted_for = None
                return
            if leader.current_term > peer.current_term:
                peer.current_term = leader.current_term
                peer.voted_for = None
            peer.state = "FOLLOWER"
            peer.reset_election_timer(self.tick)
            peer.last_heartbeat = self.tick

            ni = leader.next_index.get(pid, 1)
            prev_idx = ni - 1
            prev_term = leader.log[prev_idx - 1].term if prev_idx > 0 else 0
            # Check Log Matching Property
            if prev_idx > peer.last_log_index() or (prev_idx > 0 and peer.log[prev_idx - 1].term != prev_term):
                leader.next_index[pid] = max(1, ni - 1)
                continue

            # Truncate conflicting/stale suffix even on empty heartbeat AppendEntries (Raft §5.3)
            entries = leader.log[prev_idx:]
            if peer.last_log_index() > prev_idx:
                del peer.log[prev_idx:]
            if entries:
                peer.log.extend(entries)
            matched_idx = prev_idx + len(entries)
            leader.match_index[pid] = matched_idx
            leader.next_index[pid] = matched_idx + 1
            acks += 1

            # Monotonic peer commit_index bounded by matched_idx
            if leader.commit_index > peer.commit_index:
                peer.commit_index = max(peer.commit_index, min(leader.commit_index, matched_idx))

        # CheckQuorum: if leader cannot reach majority, step down
        if acks < quorum:
            leader.state = "FOLLOWER"
            leader.reset_election_timer(self.tick)
            return

        # Raft Figure 8 rule: ONLY commit entries from leader.current_term directly
        for idx in range(leader.last_log_index(), leader.commit_index, -1):
            if leader.log[idx - 1].term != leader.current_term:
                continue
            rep_count = 1 + sum(1 for pid in leader.peers if leader.match_index.get(pid, 0) >= idx)
            if rep_count >= quorum:
                leader.commit_index = idx
                break

    def submit_command(self, cmd: str) -> Optional[int]:
        leaders = [n for n in self.nodes.values() if n.alive and n.state == "LEADER"]
        if not leaders:
            return None
        ldr = leaders[0]
        ldr.log.append(LogEntry(term=ldr.current_term, cmd=cmd))
        return ldr.node_id

    def step(self):
        self.tick += 1
        for node in self.nodes.values():
            if not node.alive:
                continue
            if node.state == "LEADER":
                self._replicate(node)
            elif self.tick >= node.election_deadline:
                self._run_election(node)

    def check_invariants(self) -> Dict:
        # 1. Election Safety: at most 1 leader ever elected per term
        election_safety = all(len(v) <= 1 for v in self.leaders_by_term.values())
        # 2. State Machine Safety: all nodes agree on committed prefix
        sm_safety = True
        nodes_list = list(self.nodes.values())
        for i in range(len(nodes_list)):
            for j in range(i + 1, len(nodes_list)):
                a, b = nodes_list[i], nodes_list[j]
                common_c = min(a.commit_index, b.commit_index)
                for k in range(common_c):
                    if a.log[k] != b.log[k]:
                        sm_safety = False
        return {
            "election_safety": election_safety,
            "state_machine_safety": sm_safety,
            "max_term": max(n.current_term for n in nodes_list),
            "commit_indices": {n.node_id: n.commit_index for n in nodes_list},
        }


def run_demo() -> Dict:
    c = RaftCluster(n_nodes=5, seed=42, use_prevote=True)
    for _ in range(40):
        c.step()
    c.submit_command("set x=1")
    c.submit_command("set y=2")
    for _ in range(15):
        c.step()

    # 3-2 Partition: isolate node 0 & 1
    c.set_partition([{0, 1}, {2, 3, 4}])
    for _ in range(60):
        c.step()
    c.submit_command("set z=3")
    for _ in range(25):
        c.step()
    minority_terms_with_prevote = [c.nodes[0].current_term, c.nodes[1].current_term]

    # Heal partition and verify reconvergence
    c.heal_partition()
    for _ in range(40):
        c.step()
    inv = c.check_invariants()
    inv["minority_terms_during_partition"] = minority_terms_with_prevote
    return inv


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_demo()
    (out_dir / "simulation_report.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("P16 Raft simulation complete:", res)
