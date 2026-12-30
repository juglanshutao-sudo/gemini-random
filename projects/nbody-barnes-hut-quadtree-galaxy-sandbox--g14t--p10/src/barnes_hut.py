"""2D Barnes-Hut Quadtree O(N log N) gravitational N-body engine & direct O(N^2) oracle (V2)."""

from dataclasses import dataclass
import math
from typing import List, Optional, Tuple


@dataclass
class Body:
    x: float
    y: float
    vx: float
    vy: float
    mass: float


class QuadNode:
    __slots__ = ("cx", "cy", "size", "mass", "com_x", "com_y", "bodies", "children")

    def __init__(self, cx: float, cy: float, size: float):
        self.cx = cx
        self.cy = cy
        self.size = size
        self.mass = 0.0
        self.com_x = 0.0
        self.com_y = 0.0
        self.bodies: List[Body] = []
        self.children: Optional[List[Optional["QuadNode"]]] = None

    def _quad_index(self, x: float, y: float) -> int:
        return (1 if x >= self.cx else 0) + (2 if y >= self.cy else 0)

    def _make_child(self, idx: int) -> "QuadNode":
        half = 0.5 * self.size
        q = 0.25 * self.size
        nx = self.cx + (q if (idx & 1) else -q)
        ny = self.cy + (q if (idx & 2) else -q)
        return QuadNode(nx, ny, half)

    def _accumulate(self, b: Body):
        tot = self.mass + b.mass
        if tot > 0.0:
            self.com_x = (self.com_x * self.mass + b.x * b.mass) / tot
            self.com_y = (self.com_y * self.mass + b.y * b.mass) / tot
        self.mass = tot

    def insert(self, b: Body, depth: int = 0):
        if self.children is None and not self.bodies:
            self.bodies.append(b)
            self._accumulate(b)
            return

        if depth >= 28:
            # Saturated leaf holds a list of near-coincident bodies for exact exclusion
            self.bodies.append(b)
            self._accumulate(b)
            return

        if self.children is None:
            self.children = [None, None, None, None]
            old_list = self.bodies
            self.bodies = []
            for old in old_list:
                oi = self._quad_index(old.x, old.y)
                if self.children[oi] is None:
                    self.children[oi] = self._make_child(oi)
                self.children[oi].insert(old, depth + 1)

        idx = self._quad_index(b.x, b.y)
        if self.children[idx] is None:
            self.children[idx] = self._make_child(idx)
        self.children[idx].insert(b, depth + 1)
        self._accumulate(b)


def build_quadtree(bodies: List[Body]) -> QuadNode:
    if not bodies:
        return QuadNode(0.0, 0.0, 2.0)
    xs = [b.x for b in bodies]
    ys = [b.y for b in bodies]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    cx = 0.5 * (min_x + max_x)
    cy = 0.5 * (min_y + max_y)
    size = max(max_x - min_x, max_y - min_y, 1.0) * 1.05
    root = QuadNode(cx, cy, size)
    for b in bodies:
        root.insert(b)
    return root


def _force_from_node(node: QuadNode, target: Body, theta: float, G: float, eps2: float) -> Tuple[float, float]:
    if node.mass == 0.0:
        return 0.0, 0.0
    if node.children is None:
        ax = ay = 0.0
        for b in node.bodies:
            if b is target:
                continue
            dx = b.x - target.x
            dy = b.y - target.y
            d2 = dx * dx + dy * dy + eps2
            inv_r3 = G * b.mass / (d2 * math.sqrt(d2))
            ax += dx * inv_r3
            ay += dy * inv_r3
        return ax, ay

    dx = node.com_x - target.x
    dy = node.com_y - target.y
    dist2 = dx * dx + dy * dy + eps2
    dist = math.sqrt(dist2)
    if (node.size / dist) < theta:
        inv_r3 = G * node.mass / (dist2 * dist)
        return dx * inv_r3, dy * inv_r3

    ax = ay = 0.0
    for ch in node.children:
        if ch is not None:
            fx, fy = _force_from_node(ch, target, theta, G, eps2)
            ax += fx
            ay += fy
    return ax, ay


def accelerations_barnes_hut(bodies: List[Body], theta: float = 0.5, G: float = 1.0, softening: float = 0.1) -> List[Tuple[float, float]]:
    if not bodies:
        return []
    root = build_quadtree(bodies)
    eps2 = softening * softening
    return [_force_from_node(root, b, theta, G, eps2) for b in bodies]


def accelerations_direct(bodies: List[Body], G: float = 1.0, softening: float = 0.1) -> List[Tuple[float, float]]:
    eps2 = softening * softening
    n = len(bodies)
    acc = [(0.0, 0.0)] * n
    for i in range(n):
        bi = bodies[i]
        ax = ay = 0.0
        for j in range(n):
            if i == j:
                continue
            bj = bodies[j]
            dx = bj.x - bi.x
            dy = bj.y - bi.y
            d2 = dx * dx + dy * dy + eps2
            inv_r3 = G * bj.mass / (d2 * math.sqrt(d2))
            ax += dx * inv_r3
            ay += dy * inv_r3
        acc[i] = (ax, ay)
    return acc


def total_energy(bodies: List[Body], G: float = 1.0, softening: float = 0.1) -> float:
    ke = sum(0.5 * b.mass * (b.vx * b.vx + b.vy * b.vy) for b in bodies)
    pe = 0.0
    eps2 = softening * softening
    n = len(bodies)
    for i in range(n):
        for j in range(i + 1, n):
            dx = bodies[j].x - bodies[i].x
            dy = bodies[j].y - bodies[i].y
            pe -= G * bodies[i].mass * bodies[j].mass / math.sqrt(dx * dx + dy * dy + eps2)
    return ke + pe


def total_momentum(bodies: List[Body]) -> Tuple[float, float]:
    return (sum(b.mass * b.vx for b in bodies), sum(b.mass * b.vy for b in bodies))


def leapfrog_step(bodies: List[Body], dt: float = 0.02, theta: float = 0.5, G: float = 1.0, softening: float = 0.1):
    a0 = accelerations_barnes_hut(bodies, theta=theta, G=G, softening=softening)
    for b, (ax, ay) in zip(bodies, a0):
        b.vx += 0.5 * dt * ax
        b.vy += 0.5 * dt * ay
        b.x += dt * b.vx
        b.y += dt * b.vy
    a1 = accelerations_barnes_hut(bodies, theta=theta, G=G, softening=softening)
    for b, (ax, ay) in zip(bodies, a1):
        b.vx += 0.5 * dt * ax
        b.vy += 0.5 * dt * ay
