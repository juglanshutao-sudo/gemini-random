"""Discrete-event SWIM (Das, Gupta & Motivala, 2002) gossip membership & failure detector."""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

ALIVE = "ALIVE"
SUSPECT = "SUSPECT"
DEAD = "DEAD"
STATE_PRIORITY = {ALIVE: 0, SUSPECT: 1, DEAD: 2}


@dataclass
class MemberEntry:
    node_id: str
    state: str = ALIVE
    incarnation: int = 0
    suspect_since_tick: int = -1


@dataclass
class GossipUpdate:
    node_id: str
    state: str
    incarnation: int
    tx_remaining: int


class SwimNode:
    def __init__(self, node_id: str, peers: List[str], seed: int = 0) -> None:
        self.node_id = node_id
        self.incarnation = 0
        self.alive = True
        self.rng = random.Random(seed)
        self.members: Dict[str, MemberEntry] = {
            p: MemberEntry(node_id=p, state=ALIVE, incarnation=0) for p in peers
        }
        self.members[node_id] = MemberEntry(node_id=node_id, state=ALIVE, incarnation=0)
        self.gossip_queue: List[GossipUpdate] = []
        self._probe_order: List[str] = []

    def _retransmit_budget(self) -> int:
        return max(2, math.ceil(3.0 * math.log(max(len(self.members), 2))))

    def enqueue_gossip(self, node_id: str, state: str, incarnation: int) -> None:
        self.gossip_queue = [g for g in self.gossip_queue if g.node_id != node_id]
        self.gossip_queue.append(GossipUpdate(node_id, state, incarnation, self._retransmit_budget()))

    def apply_gossip(self, updates: List[Tuple[str, str, int]], tick: int) -> None:
        for target, state, inc in updates:
            # Self-refutation rule (SWIM + Lifeguard): if someone suspects us at our incarnation, refute!
            if target == self.node_id and state in (SUSPECT, DEAD) and self.alive and inc >= self.incarnation:
                self.incarnation = inc + 1
                self.members[self.node_id] = MemberEntry(self.node_id, ALIVE, self.incarnation)
                self.enqueue_gossip(self.node_id, ALIVE, self.incarnation)
                continue

            cur = self.members.get(target)
            if cur is None:
                self.members[target] = MemberEntry(target, state, inc, tick if state == SUSPECT else -1)
                self.enqueue_gossip(target, state, inc)
                continue

            # DEAD is terminal for a member identity; otherwise higher incarnation wins, then ALIVE < SUSPECT < DEAD
            if cur.state == DEAD:
                continue
            if inc > cur.incarnation or (inc == cur.incarnation and STATE_PRIORITY[state] > STATE_PRIORITY[cur.state]):
                cur.state = state
                cur.incarnation = inc
                cur.suspect_since_tick = tick if state == SUSPECT else -1
                self.enqueue_gossip(target, state, inc)

    def pop_piggyback(self, max_items: int = 4) -> List[Tuple[str, str, int]]:
        self.gossip_queue.sort(key=lambda g: -g.tx_remaining)
        batch = self.gossip_queue[:max_items]
        out = [(g.node_id, g.state, g.incarnation) for g in batch]
        for g in batch:
            g.tx_remaining -= 1
        self.gossip_queue = [g for g in self.gossip_queue if g.tx_remaining > 0]
        return out

    def next_probe_target(self) -> str | None:
        if not self._probe_order:
            cands = [nid for nid, m in self.members.items() if nid != self.node_id and m.state != DEAD]
            self.rng.shuffle(cands)
            self._probe_order = cands
        while self._probe_order:
            t = self._probe_order.pop()
            if self.members[t].state != DEAD:
                return t
        return None


class SwimCluster:
    def __init__(self, n_nodes: int = 12, k_indirect: int = 3, suspect_timeout: int = 4, seed: int = 2615) -> None:
        self.ids = [f"node-{i:02d}" for i in range(n_nodes)]
        self.nodes: Dict[str, SwimNode] = {
            nid: SwimNode(nid, self.ids, seed=seed + i * 31) for i, nid in enumerate(self.ids)
        }
        self.k_indirect = k_indirect
        self.suspect_timeout = suspect_timeout
        self.tick = 0
        self.blocked_links: Set[Tuple[str, str]] = set()
        self.rng = random.Random(seed)

    def crash_node(self, node_id: str) -> None:
        self.nodes[node_id].alive = False

    def block_link(self, a: str, b: str) -> None:
        self.blocked_links.add((a, b))
        self.blocked_links.add((b, a))

    def _can_reach(self, src: str, dst: str) -> bool:
        return self.nodes[src].alive and self.nodes[dst].alive and (src, dst) not in self.blocked_links

    def _exchange_gossip(self, a: SwimNode, b: SwimNode) -> None:
        b.apply_gossip(a.pop_piggyback(), self.tick)
        a.apply_gossip(b.pop_piggyback(), self.tick)

    def step(self) -> None:
        self.tick += 1
        for nid in self.ids:
            node = self.nodes[nid]
            if not node.alive:
                continue
            # Expire timed-out suspicions to DEAD
            for m in node.members.values():
                if m.state == SUSPECT and m.suspect_since_tick >= 0 and (self.tick - m.suspect_since_tick) >= self.suspect_timeout:
                    m.state = DEAD
                    node.enqueue_gossip(m.node_id, DEAD, m.incarnation)

            target_id = node.next_probe_target()
            if target_id is None:
                continue
            target = self.nodes[target_id]
            # 1. Direct PING
            if self._can_reach(nid, target_id) and self._can_reach(target_id, nid):
                self._exchange_gossip(node, target)
                if node.members[target_id].state == SUSPECT:
                    node.members[target_id].state = ALIVE
                    node.members[target_id].suspect_since_tick = -1
                continue

            # 2. Indirect PING-REQ via k random alive peers
            helpers = [
                p for p, m in node.members.items()
                if p not in (nid, target_id) and m.state == ALIVE
            ]
            self.rng.shuffle(helpers)
            indirect_ok = False
            for h in helpers[: self.k_indirect]:
                if self._can_reach(nid, h) and self._can_reach(h, target_id):
                    self._exchange_gossip(self.nodes[h], target)
                    self._exchange_gossip(node, self.nodes[h])
                    indirect_ok = True
                    break

            if not indirect_ok:
                entry = node.members[target_id]
                if entry.state == ALIVE:
                    entry.state = SUSPECT
                    entry.suspect_since_tick = self.tick
                    node.enqueue_gossip(target_id, SUSPECT, entry.incarnation)
