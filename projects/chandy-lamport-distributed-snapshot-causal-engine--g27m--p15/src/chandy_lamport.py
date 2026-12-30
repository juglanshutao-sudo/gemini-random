from collections import deque

class Process:
    def __init__(self, pid, balance, neighbors):
        self.pid = pid
        self.balance = balance
        self.neighbors = list(neighbors)
        # Snapshot state per snapshot_id
        self.snapshots = {}

    def start_snapshot(self, snap_id, send_marker_cb):
        if snap_id in self.snapshots:
            return
        self.snapshots[snap_id] = {
            "local_balance": self.balance,
            "channel_state": {nb: [] for nb in self.neighbors},
            "marker_seen": {nb: False for nb in self.neighbors},
            "completed": len(self.neighbors) == 0,
        }
        for nb in self.neighbors:
            send_marker_cb(self.pid, nb, snap_id)

    def on_message(self, src, amount):
        self.balance += amount
        for snap_id, st in self.snapshots.items():
            if not st["marker_seen"][src]:
                st["channel_state"][src].append(amount)

    def on_marker(self, src, snap_id, send_marker_cb):
        if snap_id not in self.snapshots:
            self.start_snapshot(snap_id, send_marker_cb)
        st = self.snapshots[snap_id]
        st["marker_seen"][src] = True
        if all(st["marker_seen"].values()):
            st["completed"] = True

class ChandyLamportNetwork:
    def __init__(self, initial_balances, edges):
        # edges: directed (u, v) FIFO channels
        self.in_neighbors = {p: [] for p in initial_balances}
        self.out_neighbors = {p: [] for p in initial_balances}
        self.channels = {}
        for u, v in edges:
            self.out_neighbors[u].append(v)
            self.in_neighbors[v].append(u)
            self.channels[(u, v)] = deque()
        self.procs = {p: Process(p, bal, self.in_neighbors[p]) for p, bal in initial_balances.items()}
        self.initial_total = sum(initial_balances.values())

    def _send_marker(self, src, dst, snap_id):
        # Wait: Process.start_snapshot sends markers on OUTGOING channels!
        pass

    def initiate_snapshot(self, initiator, snap_id):
        def send_out(u, _unused, sid):
            for v in self.out_neighbors[u]:
                self.channels[(u, v)].append(("MARKER", sid))
        proc = self.procs[initiator]
        if snap_id in proc.snapshots:
            return
        proc.snapshots[snap_id] = {
            "local_balance": proc.balance,
            "channel_state": {nb: [] for nb in self.in_neighbors[initiator]},
            "marker_seen": {nb: False for nb in self.in_neighbors[initiator]},
            "completed": len(self.in_neighbors[initiator]) == 0,
        }
        send_out(initiator, None, snap_id)

    def send_transfer(self, src, dst, amount):
        if (src, dst) not in self.channels:
            raise ValueError(f"No FIFO channel {src}->{dst}")
        if amount < 0 or self.procs[src].balance < amount:
            raise ValueError("Invalid transfer amount")
        self.procs[src].balance -= amount
        self.channels[(src, dst)].append(("APP", amount))

    def deliver_one(self, src, dst):
        q = self.channels[(src, dst)]
        if not q:
            return None
        kind, payload = q.popleft()
        proc = self.procs[dst]
        if kind == "APP":
            proc.on_message(src, payload)
        else:
            snap_id = payload
            first_time = snap_id not in proc.snapshots
            if first_time:
                proc.snapshots[snap_id] = {
                    "local_balance": proc.balance,
                    "channel_state": {nb: [] for nb in self.in_neighbors[dst]},
                    "marker_seen": {nb: False for nb in self.in_neighbors[dst]},
                    "completed": False,
                }
                for nxt in self.out_neighbors[dst]:
                    self.channels[(dst, nxt)].append(("MARKER", snap_id))
            st = proc.snapshots[snap_id]
            st["marker_seen"][src] = True
            if all(st["marker_seen"].values()):
                st["completed"] = True
        return (kind, payload)

    def drain_all(self):
        steps = 0
        while any(len(q) > 0 for q in self.channels.values()):
            for (u, v), q in self.channels.items():
                if q:
                    self.deliver_one(u, v)
                    steps += 1
        return steps

    def snapshot_summary(self, snap_id):
        local_sum = 0
        in_flight_sum = 0
        completed_all = True
        for p, proc in self.procs.items():
            st = proc.snapshots.get(snap_id)
            if not st or not st["completed"]:
                completed_all = False
            if st:
                local_sum += st["local_balance"]
                in_flight_sum += sum(sum(msgs) for msgs in st["channel_state"].values())
        return {
            "completed": completed_all,
            "local_sum": local_sum,
            "in_flight_sum": in_flight_sum,
            "global_total": local_sum + in_flight_sum,
            "conserved": (local_sum + in_flight_sum) == self.initial_total,
        }
