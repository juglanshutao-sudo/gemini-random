import json
import random

class SWIMCluster:
    def __init__(self, n_nodes=20, k_indirect=3, suspect_ticks=3, loss_rate=0.05, seed=42):
        self.rng = random.Random(seed)
        self.n = n_nodes
        self.k_indirect = k_indirect
        self.suspect_ticks = suspect_ticks
        self.loss_rate = loss_rate
        self.alive_phys = {i: True for i in range(n_nodes)}
        # Each node's local membership view: node_id -> (state, incarnation, suspect_since)
        self.views = {i: {j: ["ALIVE", 0, -1] for j in range(n_nodes)} for i in range(n_nodes)}
        self.tick = 0

    def kill_node(self, nid):
        self.alive_phys[nid] = False

    def _ping(self, src, dst):
        if not self.alive_phys[src] or not self.alive_phys[dst]:
            return False
        return self.rng.random() >= (1.0 - (1.0 - self.loss_rate) ** 2)

    def step(self):
        self.tick += 1
        live_nodes = [i for i in range(self.n) if self.alive_phys[i]]
        for i in live_nodes:
            # 1. Pick a random non-DEAD peer to probe
            candidates = [j for j in range(self.n) if j != i and self.views[i][j][0] != "DEAD"]
            if not candidates:
                continue
            target = self.rng.choice(candidates)
            ok = self._ping(i, target)
            if not ok:
                # Indirect ping-req via k random peers
                helpers = [h for h in candidates if h != target]
                self.rng.shuffle(helpers)
                for h in helpers[:self.k_indirect]:
                    if self._ping(i, h) and self._ping(h, target):
                        ok = True
                        break
            if ok:
                if self.views[i][target][0] == "SUSPECT":
                    self.views[i][target] = ["ALIVE", self.views[i][target][1] + 1, -1]
            else:
                st, inc, since = self.views[i][target]
                if st == "ALIVE":
                    self.views[i][target] = ["SUSPECT", inc, self.tick]
            # 2. Promote expired SUSPECT -> DEAD
            for j in range(self.n):
                st, inc, since = self.views[i][j]
                if st == "SUSPECT" and (self.tick - since) >= self.suspect_ticks:
                    self.views[i][j] = ["DEAD", inc, since]
            # 3. Piggyback gossip to 2 random live peers
            gossip_peers = [p for p in live_nodes if p != i]
            for p in self.rng.sample(gossip_peers, min(2, len(gossip_peers))):
                for j in range(self.n):
                    s1, inc1, _ = self.views[i][j]
                    s2, inc2, _ = self.views[p][j]
                    prio = {"ALIVE": 0, "SUSPECT": 1, "DEAD": 2}
                    if inc1 > inc2 or (inc1 == inc2 and prio[s1] > prio[s2]):
                        # If target p learns it is SUSPECT, refute!
                        if j == p and s1 == "SUSPECT":
                            self.views[p][p] = ["ALIVE", inc1 + 1, -1]
                        else:
                            self.views[p][j] = [s1, inc1, self.tick if s1 == "SUSPECT" else -1]

    def detection_stats(self, dead_id):
        live = [i for i in range(self.n) if self.alive_phys[i]]
        know_dead = sum(1 for i in live if self.views[i][dead_id][0] == "DEAD")
        false_dead = sum(1 for i in live for j in live if self.views[i][j][0] == "DEAD")
        return {"tick": self.tick, "know_dead": know_dead, "live_count": len(live), "false_positives": false_dead}

def run_demo():
    c = SWIMCluster(n_nodes=24, k_indirect=3, suspect_ticks=3, loss_rate=0.05, seed=7)
    c.kill_node(0)
    converged_tick = None
    for _ in range(40):
        c.step()
        st = c.detection_stats(0)
        if st["know_dead"] == st["live_count"] and converged_tick is None:
            converged_tick = st["tick"]
    out = {"converged_tick": converged_tick, "final": c.detection_stats(0)}
    print(json.dumps(out, indent=2))
    return out

if __name__ == "__main__":
    run_demo()
