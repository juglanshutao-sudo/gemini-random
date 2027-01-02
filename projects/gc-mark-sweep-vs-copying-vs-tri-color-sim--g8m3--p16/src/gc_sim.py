"""Garbage Collector Simulator (V2: validated refs, Cheney forwarding table, final-GC benchmark)."""
from __future__ import annotations

import json
import os
import random
from dataclasses import dataclass, field


@dataclass
class HeapObject:
    obj_id: int
    size: int
    refs: list[int] = field(default_factory=list)
    marked: bool = False
    color: str = "white"


class BaseHeap:
    def __init__(self, capacity: int = 4096):
        self.capacity = capacity
        self.objects: dict[int, HeapObject] = {}
        self.roots: set[int] = set()
        self.next_id = 1
        self.total_reclaimed = 0
        self.pause_steps: list[int] = []

    def live_bytes(self) -> int:
        return sum(o.size for o in self.objects.values())

    def _validate_ref(self, parent: int, child: int) -> None:
        if parent not in self.objects:
            raise ValueError(f"Unknown parent object id {parent}")
        if child not in self.objects:
            raise ValueError(f"Unknown child object id {child}")


class MarkSweepGC(BaseHeap):
    def alloc(self, size: int, is_root: bool = False) -> int:
        if self.live_bytes() + size > self.capacity:
            self.collect()
        if self.live_bytes() + size > self.capacity:
            raise MemoryError("OOM after Mark-Sweep GC")
        oid = self.next_id; self.next_id += 1
        self.objects[oid] = HeapObject(oid, size)
        if is_root:
            self.roots.add(oid)
        return oid

    def add_ref(self, parent: int, child: int) -> None:
        self._validate_ref(parent, child)
        self.objects[parent].refs.append(child)

    def collect(self) -> int:
        steps = 0
        for o in self.objects.values():
            o.marked = False
        stack = [r for r in self.roots if r in self.objects]
        while stack:
            oid = stack.pop()
            obj = self.objects[oid]
            if obj.marked:
                continue
            obj.marked = True
            steps += 1
            for c in obj.refs:
                if c in self.objects and not self.objects[c].marked:
                    stack.append(c)
        dead = [oid for oid, o in self.objects.items() if not o.marked]
        for oid in dead:
            self.total_reclaimed += self.objects[oid].size
            del self.objects[oid]
            steps += 1
        self.pause_steps.append(steps)
        return len(dead)


class CheneyCopyingGC(BaseHeap):
    """Cheney semi-space copying collector with explicit forwarding pointer table & ref rewriting."""

    def __init__(self, capacity: int = 4096):
        super().__init__(capacity=capacity)
        self.semi_cap = capacity // 2
        self.forwarding: dict[int, int] = {}

    def alloc(self, size: int, is_root: bool = False) -> int:
        if self.live_bytes() + size > self.semi_cap:
            self.collect()
        if self.live_bytes() + size > self.semi_cap:
            raise MemoryError("OOM after Cheney Copying GC")
        oid = self.next_id; self.next_id += 1
        self.objects[oid] = HeapObject(oid, size)
        if is_root:
            self.roots.add(oid)
        return oid

    def add_ref(self, parent: int, child: int) -> None:
        self._validate_ref(parent, child)
        self.objects[parent].refs.append(child)

    def collect(self) -> int:
        to_space: dict[int, HeapObject] = {}
        forwarding: dict[int, int] = {}
        queue: list[int] = []
        steps = 0

        def copy_obj(old_id: int) -> int:
            nonlocal steps
            if old_id in forwarding:
                return forwarding[old_id]
            new_id = old_id  # Preserve logical handle while recording explicit forwarding entry
            forwarding[old_id] = new_id
            src = self.objects[old_id]
            to_space[new_id] = HeapObject(new_id, src.size, list(src.refs))
            queue.append(new_id)
            steps += 1
            return new_id

        new_roots = set()
        for r in list(self.roots):
            if r in self.objects:
                new_roots.add(copy_obj(r))
        self.roots = new_roots

        scan = 0
        while scan < len(queue):
            oid = queue[scan]; scan += 1
            rewritten = []
            for c in to_space[oid].refs:
                if c in self.objects:
                    rewritten.append(copy_obj(c))
            to_space[oid].refs = rewritten

        reclaimed_count = len(self.objects) - len(to_space)
        for oid, o in self.objects.items():
            if oid not in forwarding:
                self.total_reclaimed += o.size
        self.forwarding = forwarding
        self.objects = to_space
        self.pause_steps.append(steps)
        return reclaimed_count


class IncrementalTriColorGC(BaseHeap):
    def __init__(self, capacity: int = 4096, step_budget: int = 4, use_write_barrier: bool = True):
        super().__init__(capacity=capacity)
        self.step_budget = step_budget
        self.use_write_barrier = use_write_barrier
        self.marking = False
        self.gray_queue: list[int] = []
        self.barrier_triggers = 0

    def _start_marking(self) -> None:
        self.marking = True
        for o in self.objects.values():
            o.color = "white"
        self.gray_queue = []
        for r in self.roots:
            if r in self.objects:
                self.objects[r].color = "gray"
                self.gray_queue.append(r)

    def _mark_step(self, budget: int) -> int:
        steps = 0
        while self.gray_queue and steps < budget:
            oid = self.gray_queue.pop()
            if oid not in self.objects:
                continue
            obj = self.objects[oid]
            if obj.color == "black":
                continue
            obj.color = "black"
            steps += 1
            for c in obj.refs:
                if c in self.objects and self.objects[c].color == "white":
                    self.objects[c].color = "gray"
                    self.gray_queue.append(c)
        if not self.gray_queue:
            dead = [oid for oid, o in self.objects.items() if o.color == "white"]
            for oid in dead:
                self.total_reclaimed += self.objects[oid].size
                del self.objects[oid]
                steps += 1
            self.marking = False
        self.pause_steps.append(steps)
        return steps

    def alloc(self, size: int, is_root: bool = False) -> int:
        if self.marking:
            self._mark_step(self.step_budget)
        elif self.live_bytes() + size > int(self.capacity * 0.65):
            self._start_marking()
            self._mark_step(self.step_budget)
        while self.live_bytes() + size > self.capacity:
            if not self.marking:
                self._start_marking()
            self._mark_step(len(self.objects) + 1)
            if self.live_bytes() + size > self.capacity and not self.marking:
                raise MemoryError("OOM after Incremental Tri-Color GC")
        oid = self.next_id; self.next_id += 1
        obj = HeapObject(oid, size)
        if self.marking:
            obj.color = "gray"
            self.gray_queue.append(oid)
        self.objects[oid] = obj
        if is_root:
            self.roots.add(oid)
        return oid

    def add_ref(self, parent: int, child: int) -> None:
        self._validate_ref(parent, child)
        self.objects[parent].refs.append(child)
        if self.marking and self.use_write_barrier:
            if self.objects[parent].color == "black" and self.objects[child].color == "white":
                self.objects[child].color = "gray"
                self.gray_queue.append(child)
                self.barrier_triggers += 1

    def finish_cycle(self) -> None:
        if not self.marking:
            self._start_marking()
        while self.marking:
            self._mark_step(self.step_budget)


def run_benchmark() -> dict:
    results = {}
    for name, cls in [
        ("Mark-Sweep-STW", lambda: MarkSweepGC(capacity=4096)),
        ("Cheney-Copying", lambda: CheneyCopyingGC(capacity=4096)),
        ("Incremental-TriColor", lambda: IncrementalTriColorGC(capacity=4096, step_budget=6)),
    ]:
        rng = random.Random(42)
        gc = cls()
        long_lived = [gc.alloc(64, is_root=True) for _ in range(10)]
        for step in range(250):
            a = gc.alloc(48, is_root=True)
            b = gc.alloc(48, is_root=True)
            gc.add_ref(a, b); gc.add_ref(b, a)
            gc.roots.discard(a); gc.roots.discard(b)
            if step % 25 == 0:
                p = rng.choice(long_lived)
                child = gc.alloc(32, is_root=False)
                gc.add_ref(p, child)
        # Final collection so floating garbage is eliminated identically across all 3 collectors
        if isinstance(gc, IncrementalTriColorGC):
            gc.finish_cycle()
        else:
            gc.collect()
        pauses = sorted(gc.pause_steps) or [0]
        p99 = pauses[min(len(pauses) - 1, int(0.99 * len(pauses)))]
        results[name] = {
            "collections_or_steps": len(pauses),
            "max_pause_work": max(pauses),
            "p99_pause_work": p99,
            "total_reclaimed_bytes": gc.total_reclaimed,
            "live_objects": len(gc.objects),
        }
    res_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")
    os.makedirs(res_dir, exist_ok=True)
    with open(os.path.join(res_dir, "gc_metrics.json"), "w") as f:
        json.dump(results, f, indent=2)
    return results


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
