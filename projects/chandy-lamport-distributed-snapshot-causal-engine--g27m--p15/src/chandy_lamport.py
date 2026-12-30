import math
from collections import deque

class Process:
    def __init__(self, pid, balance, in_neighbors, out_neighbors):
        self.pid = pid
        self.balance = balance
        self.in_neighbors = list(in_neighbors)
        self.out_neighbors = list(out_neighbors)
        self.snapshots = {}

    def record_and_broadcast(self, snap_id, send_marker_cb):
        if snap_id in self.snapshots:
            return
        self.snapshots[snap_id] = {
            "local_balance": self.balance,
            "channel_state": {nb: [] for nb in self.in_neighbors},
            "marker_seen": {nb: False for nb in self.in_neighbors},
            "completed": len(self.in_neighbors) == 0,
        }
        for dst in self.out_neighbors:
            send_marker_cb(self.pid, dst, snap_id)

    def on_message(self, src, amount):
        if src not in self.in_neighbors:
            raise ValueError(f"Unknown incoming sender {src} -> {self.pid}")
        self.balance += amount
        for st in self.snapshots.values():
            if not st["marker_seen"][src]:
                st["channel_state"][src].append(amount)

    def on_marker(self, src, snap_id, send_marker_cb):
        if src not in self.in_neighbors:
            raise ValueError(f"Unknown marker sender {src} -> {self.pid}")
        if snap_id not in self.snapshots:
            self.record_and_broadcast(snap_id, send_marker_cb)
        st = self.snapshots[snap_id]
        st["marker_seen"][src] = True
        if all(st["marker_seen"].values()):
            st["completed"] = True

class ChandyLamportNetwork:
    def __init__(self, initial_balances, edges):
        self.in_neighbors = {p: [] for p in initial_balances}
        self.out_neighbors = {p: [] for p in initial_balances}
        self.channels = {}
        seen_edges = set()
        for u, v in edges:
            if (u, v) in seen_edges:
                continue
            seen_edges.add((u, v))
            self.out_neighbors[u].append(v)
            self.in_neighbors[v].append(u)
            self.channels[(u, v)] = deque()
        self.procs = {p: Process(p, bal, self.in_neighbors[p], self.out_neighbors[p]) for p, bal in initial_balances.items()}
        self.initial_total = sum(initial_balances.values())

    def _enqueue_marker(self, src, dst, snap_id):
        self.channels[(src, dst)].append(("MARKER", snap_id))

    def initiate_snapshot(self, initiator, snap_id):
        if initiator not in self.procs:
            raise ValueError(f"Unknown process {initiator}")
        self.procs[initiator].record_and_broadcast(snap_id, self._enqueue_marker)

    def send_transfer(self, src, dst, amount):
        if (src, dst) not in self.channels:
            raise ValueError(f"No FIFO channel {src}->{dst}")
        if not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount < 0 or self.procs[src].balance < amount:
            raise ValueError("Invalid transfer amount")
        self.procs[src].balance -= amount
        self.channels[(src, dst)].append(("APP", amount))

    def deliver_one(self, src, dst):
        if (src, dst) not in self.channels:
            raise ValueError(f"No FIFO channel {src}->{dst}")
        q = self.channels[(src, dst)]
        if not q:
            return None
        kind, payload = q.popleft()
        proc = self.procs[dst]
        if kind == "APP":
            proc.on_message(src, payload)
        else:
            proc.on_marker(src, payload, self._enqueue_marker)
        return (kind, payload)

    def drain_all(self):
        steps = 0
        while any(len(q) > 0 for q in self.channels.values()):
            for (u, v), q in self.channels.items():
                if q:
                    self.deliver_one(u, v); steps += 1
        return steps

    def snapshot_summary(self, snap_id):
        local_sum = 0
        in_flight_sum = 0
        unreachable = []
        completed_all = True
        for p, proc in self.procs.items():
            st = proc.snapshots.get(snap_id)
            if not st:
                completed_all = False; unreachable.append(p)
            else:
                if not st["completed"]:
                    completed_all = False
                local_sum += st["local_balance"]
                in_flight_sum += sum(sum(msgs) for msgs in st["channel_state"].values())
        return {
            "completed": completed_all,
            "unreachable": unreachable,
            "local_sum": local_sum,
            "in_flight_sum": in_flight_sum,
            "global_total": local_sum + in_flight_sum,
            "conserved": (local_sum + in_flight_sum) == self.initial_total,
        }
