"""Global Multimodal Function Optimization 4-Solver Engine (V2: exact (fe, best) traces & strict FE budget)."""
from __future__ import annotations
import math
from typing import Callable, Dict, List, Tuple
import numpy as np


def rastrigin(x: np.ndarray) -> float:
    return float(10.0 * x.size + np.sum(x * x - 10.0 * np.cos(2.0 * np.pi * x)))


def ackley(x: np.ndarray) -> float:
    d = x.size
    s1 = float(np.sum(x * x)) / d
    s2 = float(np.sum(np.cos(2.0 * np.pi * x))) / d
    return float(-20.0 * math.exp(-0.2 * math.sqrt(s1)) - math.exp(s2) + 20.0 + math.e)


def rosenbrock(x: np.ndarray) -> float:
    if x.size < 2:
        raise ValueError("Rosenbrock requires dim >= 2")
    return float(np.sum(100.0 * (x[1:] - x[:-1] ** 2) ** 2 + (1.0 - x[:-1]) ** 2))


def griewank(x: np.ndarray) -> float:
    idx = np.sqrt(np.arange(1, x.size + 1, dtype=np.float64))
    return float(1.0 + np.sum(x * x) / 4000.0 - np.prod(np.cos(x / idx)))


PROBLEMS: Dict[str, Tuple[Callable[[np.ndarray], float], float, float]] = {
    "Rastrigin": (rastrigin, -5.12, 5.12),
    "Ackley": (ackley, -5.0, 5.0),
    "Rosenbrock": (rosenbrock, -3.0, 3.0),
    "Griewank": (griewank, -10.0, 10.0),
}


def solve_de(fn, dim: int, lo: float, hi: float, budget: int, seed: int) -> Tuple[float, List[Tuple[int, float]], int]:
    rng = np.random.default_rng(seed)
    pop_size = max(12, min(40, 6 * dim))
    pop = rng.uniform(lo, hi, size=(pop_size, dim))
    fit = np.full(pop_size, np.inf, dtype=np.float64)
    fe = 0
    best = float("inf")
    trace: List[Tuple[int, float]] = []
    for i in range(pop_size):
        if fe >= budget:
            break
        val = fn(pop[i]); fe += 1
        fit[i] = val
        if val < best:
            best = float(val)
        if fe == 1 or fe % max(1, pop_size // 2) == 0:
            trace.append((fe, best))
    F, CR = 0.7, 0.85
    while fe < budget:
        for i in range(pop_size):
            if fe >= budget:
                break
            idxs = [j for j in range(pop_size) if j != i]
            a, b, c = pop[rng.choice(idxs, size=3, replace=False)]
            mutant = np.clip(a + F * (b - c), lo, hi)
            j_rand = int(rng.integers(0, dim))
            mask = rng.random(dim) < CR
            mask[j_rand] = True
            trial = np.where(mask, mutant, pop[i])
            t_fit = fn(trial); fe += 1
            if t_fit <= fit[i]:
                pop[i] = trial; fit[i] = t_fit
                if t_fit < best:
                    best = float(t_fit)
        trace.append((fe, best))
    return best, trace, fe


def solve_pso(fn, dim: int, lo: float, hi: float, budget: int, seed: int) -> Tuple[float, List[Tuple[int, float]], int]:
    rng = np.random.default_rng(seed)
    n_part = max(12, min(40, 6 * dim))
    pos = rng.uniform(lo, hi, size=(n_part, dim))
    span = hi - lo
    vel = rng.uniform(-0.1 * span, 0.1 * span, size=(n_part, dim))
    pbest = pos.copy()
    pfit = np.full(n_part, np.inf, dtype=np.float64)
    gbest = pos[0].copy()
    gfit = float("inf")
    fe = 0
    trace: List[Tuple[int, float]] = []
    for i in range(n_part):
        if fe >= budget:
            break
        val = fn(pos[i]); fe += 1
        pfit[i] = val
        if val < gfit:
            gfit = float(val); gbest = pos[i].copy()
        if fe == 1 or fe % max(1, n_part // 2) == 0:
            trace.append((fe, gfit))
    c1, c2 = 1.5, 1.5
    max_iters = max(1, (budget - fe) // n_part)
    it = 0
    while fe < budget:
        w = 0.9 - 0.5 * min(1.0, it / max(max_iters, 1))
        it += 1
        r1 = rng.random((n_part, dim))
        r2 = rng.random((n_part, dim))
        vel = np.clip(w * vel + c1 * r1 * (pbest - pos) + c2 * r2 * (gbest - pos), -0.3 * span, 0.3 * span)
        pos = np.clip(pos + vel, lo, hi)
        for i in range(n_part):
            if fe >= budget:
                break
            val = fn(pos[i]); fe += 1
            if val < pfit[i]:
                pfit[i] = val; pbest[i] = pos[i].copy()
                if val < gfit:
                    gfit = float(val); gbest = pos[i].copy()
        trace.append((fe, gfit))
    return gfit, trace, fe


def solve_sa(fn, dim: int, lo: float, hi: float, budget: int, seed: int) -> Tuple[float, List[Tuple[int, float]], int]:
    rng = np.random.default_rng(seed)
    x = rng.uniform(lo, hi, size=dim)
    fx = fn(x)
    best = float(fx)
    fe = 1
    span = hi - lo
    t0 = max(1.0, abs(fx) * 0.5)
    trace: List[Tuple[int, float]] = [(1, best)]
    stride = max(1, budget // 80)
    while fe < budget:
        frac = fe / budget
        temp = max(1e-6, t0 * ((1e-4) ** frac))
        step_scale = span * 0.25 * (1.0 - 0.92 * frac)
        cand = np.clip(x + rng.normal(0.0, step_scale, size=dim), lo, hi)
        fc = fn(cand); fe += 1
        diff = fc - fx
        if diff <= 0.0 or rng.random() < math.exp(-min(diff / temp, 50.0)):
            x, fx = cand, fc
            if fx < best:
                best = float(fx)
        if fe % stride == 0 or fe == budget:
            trace.append((fe, best))
    return best, trace, fe


def solve_multistart_nm(fn, dim: int, lo: float, hi: float, budget: int, seed: int) -> Tuple[float, List[Tuple[int, float]], int]:
    rng = np.random.default_rng(seed)
    best = float("inf")
    fe = 0
    trace: List[Tuple[int, float]] = []
    span = hi - lo
    stride = max(1, budget // 80)
    while fe < budget:
        x0 = rng.uniform(lo, hi, size=dim)
        simplex = np.zeros((dim + 1, dim), dtype=np.float64)
        simplex[0] = x0
        for j in range(dim):
            pt = x0.copy()
            step = 0.12 * span
            pt[j] = pt[j] + step if pt[j] + step <= hi else pt[j] - step
            simplex[j + 1] = np.clip(pt, lo, hi)
        fvals = np.full(dim + 1, np.inf, dtype=np.float64)
        inited = 0
        for j in range(dim + 1):
            if fe >= budget:
                break
            fvals[j] = fn(simplex[j]); fe += 1; inited += 1
            if fvals[j] < best:
                best = float(fvals[j])
            if fe == 1 or fe % stride == 0:
                trace.append((fe, best))
        if inited < dim + 1:
            break
        local_budget = min(budget - fe, 80 * dim)
        used = 0
        while used < local_budget and fe < budget:
            order = np.argsort(fvals)
            simplex = simplex[order]; fvals = fvals[order]
            if float(np.max(np.abs(simplex - simplex[0]))) < 1e-6:
                break
            centroid = np.mean(simplex[:-1], axis=0)
            xr = np.clip(centroid + (centroid - simplex[-1]), lo, hi)
            fr = fn(xr); fe += 1; used += 1
            if fr < best:
                best = float(fr)
            if fvals[0] <= fr < fvals[-2]:
                simplex[-1], fvals[-1] = xr, fr
            elif fr < fvals[0] and fe < budget:
                xe = np.clip(centroid + 2.0 * (xr - centroid), lo, hi)
                fe_v = fn(xe); fe += 1; used += 1
                if fe_v < best:
                    best = float(fe_v)
                if fe_v < fr:
                    simplex[-1], fvals[-1] = xe, fe_v
                else:
                    simplex[-1], fvals[-1] = xr, fr
            elif fe < budget:
                xc = np.clip(centroid + 0.5 * (simplex[-1] - centroid), lo, hi)
                fc = fn(xc); fe += 1; used += 1
                if fc < best:
                    best = float(fc)
                if fc < fvals[-1]:
                    simplex[-1], fvals[-1] = xc, fc
                else:
                    for j in range(1, dim + 1):
                        if fe >= budget:
                            break
                        simplex[j] = simplex[0] + 0.5 * (simplex[j] - simplex[0])
                        fvals[j] = fn(simplex[j]); fe += 1; used += 1
                        if fvals[j] < best:
                            best = float(fvals[j])
            if fe % stride == 0 or fe == budget:
                trace.append((fe, best))
    return best, trace, fe


SOLVERS = {
    "Differential Evolution": solve_de,
    "Particle Swarm (PSO)": solve_pso,
    "Adaptive Sim. Annealing": solve_sa,
    "Multi-Start Nelder-Mead": solve_multistart_nm,
}
