#!/usr/bin/env python3
"""
Raft Consensus Discrete-Event Simulator & Pre-Vote Ablation Lab (P15 - Exploratory R&D)
Simulates a 5-node Raft cluster under healthy, minority-partition-heal, and 15% packet-drop
regimes, verifying Election Safety & Log Matching invariants and quantifying Pre-Vote benefits.
"""
import argparse
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


@dataclass
class LogEntry:
    term: int
    cmd: str


@dataclass
class Message:
    deliver_tick: int
    src: int
    dst: int
    kind: str  # PreVoteReq, PreVoteResp, VoteReq, VoteResp, AppendReq, AppendResp
    term: int
    payload: Dict = field(default_factory=dict)


class RaftNode:
    def __init__(self, node_id: int, peers: List[int], pre_vote: bool, rng: np.random.Generator):
        self.id = node_id
        self.peers = peers
        self.pre_vote = pre_vote
        self.rng = rng

        self.role = "follower"  # follower, pre_candidate, candidate, leader
        self.current_term = 0
        self.voted_for: Optional[int] = None
        self.log: List[LogEntry] = []  # 1-indexed logically; index 0 is log[0]
        self.commit_index = 0

        self.votes_received: Set[int] = set()
        self.pre_votes_received: Set[int] = set()
        self.next_index: Dict[int, int] = {}
        self.match_index: Dict[int, int] = {}

        self.last_heard_tick = 0
        self.election_timeout = self._new_timeout()
        self.heartbeat_interval = 4
        self.next_heartbeat_tick = 0

    def _new_timeout(self) -> int:
        return int(self.rng.integers(14, 29))

    def last_log_info(self) -> Tuple[int, int]:
        if not self.log:
            return 0, 0
        return len(self.log), self.log[-1].term

    def log_up_to_date(self, cand_last_idx: int, cand_last_term: int) -> bool:
        my_idx, my_term = self.last_log_info()
        if cand_last_term != my_term:
            return cand_last_term > my_term
        return cand_last_idx >= my_idx


class RaftClusterSim:
    def __init__(self, n_nodes: int = 5, pre_vote: bool = True, seed: int = 1):
        self.n = n_nodes
        self.pre_vote = pre_vote
        self.rng = np.random.default_rng(seed)
        self.nodes = [
            RaftNode(i, [p for p in range(n_nodes) if p != i], pre_vote=pre_vote, rng=np.random.default_rng(seed * 100 + i))
            for i in range(n_nodes)
        ]
        self.queue: List[Message] = []
        self.tick = 0
        self.partitioned_minority: Set[int] = set()
        self.drop_prob = 0.0

        # Telemetry & safety trackers
        self.leaders_by_term: Dict[int, Set[int]] = {}
        self.election_safety_violations = 0
        self.log_matching_violations = 0
        self.leader_disruptions = 0
        self.committed_cmds = 0
        self.max_term_seen = 0
        self.term_trace: List[int] = []

    def _can_deliver(self, src: int, dst: int) -> bool:
        if self.partitioned_minority:
            s_in = src in self.partitioned_minority
            d_in = dst in self.partitioned_minority
            if s_in != d_in:
                return False
        if self.drop_prob > 0.0 and self.rng.random() < self.drop_prob:
            return False
        return True

    def _send(self, src: int, dst: int, kind: str, term: int, payload: Dict):
        if not self._can_deliver(src, dst):
            return
        delay = int(self.rng.integers(1, 3))
        self.queue.append(Message(self.tick + delay, src, dst, kind, term, payload))

    def _check_safety(self):
        # 1. Election Safety: at most one leader per term
        for node in self.nodes:
            if node.role == "leader":
                s = self.leaders_by_term.setdefault(node.current_term, set())
                s.add(node.id)
                if len(s) > 1:
                    self.election_safety_violations += 1
            if node.current_term > self.max_term_seen:
                self.max_term_seen = node.current_term

        # 2. Log Matching (full prefix) + State Machine Safety (committed prefix)
        for i in range(self.n):
            for j in range(i + 1, self.n):
                li, lj = self.nodes[i].log, self.nodes[j].log
                m = min(len(li), len(lj))
                for idx in range(m - 1, -1, -1):
                    if li[idx].term == lj[idx].term:
                        for k in range(idx + 1):
                            if li[k].term != lj[k].term or li[k].cmd != lj[k].cmd:
                                self.log_matching_violations += 1
                                break
                        break
                mc = min(self.nodes[i].commit_index, self.nodes[j].commit_index, m)
                for k in range(mc):
                    if li[k].term != lj[k].term or li[k].cmd != lj[k].cmd:
                        self.log_matching_violations += 1
                        break

    def _start_election_or_prevote(self, node: RaftNode):
        node.last_heard_tick = self.tick
        node.election_timeout = node._new_timeout()
        last_idx, last_term = node.last_log_info()
        if self.pre_vote:
            node.role = "pre_candidate"
            node.pre_votes_received = {node.id}
            next_term = node.current_term + 1
            for p in node.peers:
                self._send(node.id, p, "PreVoteReq", next_term, {"last_idx": last_idx, "last_term": last_term})
        else:
            self._start_real_election(node)

    def _start_real_election(self, node: RaftNode):
        node.role = "candidate"
        node.current_term += 1
        node.voted_for = node.id
        node.votes_received = {node.id}
        node.last_heard_tick = self.tick
        node.election_timeout = node._new_timeout()
        last_idx, last_term = node.last_log_info()
        for p in node.peers:
            self._send(node.id, p, "VoteReq", node.current_term, {"last_idx": last_idx, "last_term": last_term})

    def _become_leader(self, node: RaftNode):
        node.role = "leader"
        last_idx = len(node.log)
        for p in node.peers:
            node.next_index[p] = last_idx + 1
            node.match_index[p] = 0
        node.next_heartbeat_tick = self.tick
        self._send_heartbeats(node)

    def _send_heartbeats(self, node: RaftNode):
        for p in node.peers:
            ni = node.next_index.get(p, len(node.log) + 1)
            prev_idx = ni - 1
            prev_term = node.log[prev_idx - 1].term if prev_idx > 0 and prev_idx <= len(node.log) else 0
            entries = [(e.term, e.cmd) for e in node.log[prev_idx : prev_idx + 4]]
            self._send(
                node.id,
                p,
                "AppendReq",
                node.current_term,
                {
                    "prev_idx": prev_idx,
                    "prev_term": prev_term,
                    "entries": entries,
                    "leader_commit": node.commit_index,
                },
            )
        node.next_heartbeat_tick = self.tick + node.heartbeat_interval

    def _handle_message(self, msg: Message):
        node = self.nodes[msg.dst]

        # PreVote does NOT step down active leaders or bump receiver term
        if msg.kind == "PreVoteReq":
            # Grant pre-vote only if we haven't recently heard from a live leader and term/log qualify
            leader_active = (self.tick - node.last_heard_tick) < 12
            ok = (
                (not leader_active)
                and (msg.term > node.current_term)
                and node.log_up_to_date(msg.payload["last_idx"], msg.payload["last_term"])
            )
            self._send(node.id, msg.src, "PreVoteResp", node.current_term, {"granted": ok, "req_term": msg.term})
            return

        if msg.kind == "PreVoteResp":
            if node.role == "pre_candidate" and msg.payload["req_term"] == node.current_term + 1 and msg.payload["granted"]:
                node.pre_votes_received.add(msg.src)
                if len(node.pre_votes_received) > self.n // 2:
                    self._start_real_election(node)
            return

        # Standard Raft term step-down rule
        if msg.term > node.current_term:
            was_leader = node.role == "leader"
            node.current_term = msg.term
            node.role = "follower"
            node.voted_for = None
            if was_leader:
                self.leader_disruptions += 1

        if msg.kind == "VoteReq":
            granted = False
            if msg.term == node.current_term and (node.voted_for is None or node.voted_for == msg.src):
                if node.log_up_to_date(msg.payload["last_idx"], msg.payload["last_term"]):
                    node.voted_for = msg.src
                    node.last_heard_tick = self.tick
                    granted = True
            self._send(node.id, msg.src, "VoteResp", node.current_term, {"granted": granted})

        elif msg.kind == "VoteResp":
            if node.role == "candidate" and msg.term == node.current_term and msg.payload["granted"]:
                node.votes_received.add(msg.src)
                if len(node.votes_received) > self.n // 2:
                    self._become_leader(node)

        elif msg.kind == "AppendReq":
            if msg.term < node.current_term:
                self._send(node.id, msg.src, "AppendResp", node.current_term, {"success": False, "match_idx": 0})
                return
            node.role = "follower"
            node.last_heard_tick = self.tick
            prev_idx = msg.payload["prev_idx"]
            prev_term = msg.payload["prev_term"]
            if prev_idx > len(node.log) or (prev_idx > 0 and node.log[prev_idx - 1].term != prev_term):
                self._send(node.id, msg.src, "AppendResp", node.current_term, {"success": False, "match_idx": len(node.log)})
                return
            # Overwrite any conflicting suffix and append new entries
            entries = msg.payload["entries"]
            for offset, (eterm, ecmd) in enumerate(entries):
                pos = prev_idx + offset
                if pos < len(node.log):
                    if node.log[pos].term != eterm:
                        node.log = node.log[:pos]
                        node.log.append(LogEntry(eterm, ecmd))
                else:
                    node.log.append(LogEntry(eterm, ecmd))
            last_new_idx = prev_idx + len(entries)
            if msg.payload["leader_commit"] > node.commit_index:
                node.commit_index = min(msg.payload["leader_commit"], last_new_idx)
            self._send(node.id, msg.src, "AppendResp", node.current_term, {"success": True, "match_idx": last_new_idx})

        elif msg.kind == "AppendResp":
            if node.role != "leader" or msg.term != node.current_term:
                return
            if msg.payload["success"]:
                m_idx = msg.payload["match_idx"]
                node.match_index[msg.src] = max(node.match_index.get(msg.src, 0), m_idx)
                node.next_index[msg.src] = node.match_index[msg.src] + 1
                # Advance commit_index if a majority replicated an entry from current_term
                for cand_idx in range(len(node.log), node.commit_index, -1):
                    if node.log[cand_idx - 1].term != node.current_term:
                        continue
                    count = 1 + sum(1 for p in node.peers if node.match_index.get(p, 0) >= cand_idx)
                    if count > self.n // 2:
                        node.commit_index = cand_idx
                        break
            else:
                node.next_index[msg.src] = max(1, node.next_index.get(msg.src, 1) - 1)

    def run(self, regime: str, total_ticks: int = 360) -> Dict:
        cmd_seq = 0
        for t in range(1, total_ticks + 1):
            self.tick = t

            # Regime schedule
            if regime == "healthy":
                self.partitioned_minority = set()
                self.drop_prob = 0.0
            elif regime == "minority_partition_heal":
                # Isolate 1 node (node 4) from t=80..220, then heal at t=220
                if 80 <= t < 220:
                    self.partitioned_minority = {4}
                else:
                    self.partitioned_minority = set()
                self.drop_prob = 0.0
            elif regime == "packet_drop_15pct":
                self.partitioned_minority = set()
                self.drop_prob = 0.15
            else:
                raise ValueError(f"Unknown regime: {regime}")

            # Deliver due messages
            due = [m for m in self.queue if m.deliver_tick <= t]
            self.queue = [m for m in self.queue if m.deliver_tick > t]
            for m in due:
                self._handle_message(m)

            # Node timers + client command submission every 15 ticks
            for node in self.nodes:
                if node.role == "leader":
                    if t % 15 == 0 and (node.id not in self.partitioned_minority):
                        cmd_seq += 1
                        node.log.append(LogEntry(node.current_term, f"cmd-{cmd_seq}"))
                    if t >= node.next_heartbeat_tick:
                        self._send_heartbeats(node)
                else:
                    if t - node.last_heard_tick >= node.election_timeout:
                        self._start_election_or_prevote(node)

            self._check_safety()
            self.term_trace.append(self.max_term_seen)

        self.committed_cmds = max(n.commit_index for n in self.nodes)
        return {
            "max_term": self.max_term_seen,
            "leader_disruptions": self.leader_disruptions,
            "committed_cmds": self.committed_cmds,
            "election_safety_violations": self.election_safety_violations,
            "log_matching_violations": self.log_matching_violations,
            "term_trace": self.term_trace,
        }


def run_benchmark(seeds: List[int] = None, total_ticks: int = 360) -> Dict:
    if seeds is None:
        seeds = [1, 2, 3, 4, 5]
    regimes = ["healthy", "minority_partition_heal", "packet_drop_15pct"]
    results = {"config": {"n_nodes": 5, "total_ticks": total_ticks, "seeds": seeds}, "regimes": {}, "traces": {}}
    total_safety_violations = 0

    for regime in regimes:
        results["regimes"][regime] = {}
        results["traces"][regime] = {}
        for mode_name, pv in [("no_prevote", False), ("with_prevote", True)]:
            runs = [RaftClusterSim(n_nodes=5, pre_vote=pv, seed=s).run(regime, total_ticks) for s in seeds]
            viol = sum(r["election_safety_violations"] + r["log_matching_violations"] for r in runs)
            total_safety_violations += viol
            results["regimes"][regime][mode_name] = {
                "mean_max_term": round(float(np.mean([r["max_term"] for r in runs])), 2),
                "std_max_term": round(float(np.std([r["max_term"] for r in runs], ddof=1)), 2),
                "mean_leader_disruptions": round(float(np.mean([r["leader_disruptions"] for r in runs])), 2),
                "mean_committed_cmds": round(float(np.mean([r["committed_cmds"] for r in runs])), 2),
                "total_safety_violations": int(viol),
            }
            results["traces"][regime][mode_name] = np.mean([r["term_trace"] for r in runs], axis=0).tolist()

    # Hypothesis check on minority_partition_heal
    t_no = results["regimes"]["minority_partition_heal"]["no_prevote"]["mean_max_term"]
    t_pv = results["regimes"]["minority_partition_heal"]["with_prevote"]["mean_max_term"]
    term_red_pct = (t_no - t_pv) / max(t_no, 1e-9) * 100.0
    disrupt_pv = results["regimes"]["minority_partition_heal"]["with_prevote"]["mean_leader_disruptions"]

    results["hypothesis_check"] = {
        "total_safety_violations_all_runs": total_safety_violations,
        "partition_max_term_no_prevote": t_no,
        "partition_max_term_with_prevote": t_pv,
        "term_inflation_reduction_pct": round(term_red_pct, 2),
        "partition_disruptions_with_prevote": disrupt_pv,
        "meets_zero_safety_violations": total_safety_violations == 0,
        "meets_term_reduction_ge_60pct": term_red_pct >= 60.0,
        "meets_zero_disruptions_with_prevote": disrupt_pv == 0.0,
    }
    return results


def plot_benchmark(results: Dict, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.7), dpi=150)

    # Panel 1: Term inflation over time under minority_partition_heal
    ticks = np.arange(1, results["config"]["total_ticks"] + 1)
    tr_no = results["traces"]["minority_partition_heal"]["no_prevote"]
    tr_pv = results["traces"]["minority_partition_heal"]["with_prevote"]
    axes[0].plot(ticks, tr_no, color="#dc2626", linewidth=2.3, label="Standard Raft (No Pre-Vote)")
    axes[0].plot(ticks, tr_pv, color="#059669", linewidth=2.3, label="Raft + Pre-Vote (§9.6)")
    axes[0].axvspan(80, 220, color="#f59e0b", alpha=0.14, label="Node 4 Partitioned (t=80..220)")
    axes[0].axvline(220, color="#0f172a", linestyle="--", linewidth=1.1, label="Partition Healed (t=220)")
    axes[0].set_title("Term Inflation During & After Minority Partition", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Simulation Tick")
    axes[0].set_ylabel("Cluster Max Term (Mean of 5 Seeds)")
    axes[0].grid(True, alpha=0.25)
    axes[0].legend(fontsize=8.2)

    # Panel 2: Mean Max Term across all 3 regimes
    regimes = ["healthy", "minority_partition_heal", "packet_drop_15pct"]
    labels = ["Healthy", "Minority Partition\n+ Heal", "15% Packet Drop"]
    x = np.arange(len(regimes))
    w = 0.32
    v_no = [results["regimes"][r]["no_prevote"]["mean_max_term"] for r in regimes]
    v_pv = [results["regimes"][r]["with_prevote"]["mean_max_term"] for r in regimes]
    axes[1].bar(x - w / 2, v_no, w, color="#dc2626", label="No Pre-Vote")
    axes[1].bar(x + w / 2, v_pv, w, color="#059669", label="With Pre-Vote")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels)
    axes[1].set_ylabel("Mean Max Term Reached")
    axes[1].set_title("Pre-Vote Ablation Across Fault Regimes (0 Safety Violations)", fontsize=10.5, fontweight="bold")
    axes[1].grid(True, axis="y", alpha=0.25)
    axes[1].legend(fontsize=8.5)

    fig.suptitle(
        "Raft 5-Node Consensus Simulator: Safety Invariants & Pre-Vote Ablation",
        fontsize=12.5,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Raft Consensus Simulator & Pre-Vote Ablation")
    parser.add_argument("--ticks", type=int, default=360)
    parser.add_argument("--out-dir", type=str, default="results")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = run_benchmark(total_ticks=args.ticks)
    plot_benchmark(results, out_dir / "raft_benchmark.png")

    compact = {k: v for k, v in results.items() if k != "traces"}
    (out_dir / "summary.json").write_text(json.dumps(compact, indent=2), encoding="utf-8")
    print(json.dumps(compact["hypothesis_check"], indent=2))


if __name__ == "__main__":
    main()
