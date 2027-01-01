#!/usr/bin/env python3
"""Batch 82 P11: P^2 (Jain-Chlamtac 1985) vs Reservoir, GK, and Exact Quantile Lab."""
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201
SEEDS = [101 + i for i in range(12)]


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    sd_d = math.sqrt(var_d)
    if sd_d == 0.0:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": t_stat,
        "significant": abs(t_stat) > T_CRIT_DF11,
        "deterministic": False,
    }


class PSquareQuantile:
    """Jain & Chlamtac (1985) 5-marker O(1)-space P^2 quantile estimator."""
    def __init__(self, p: float):
        self.p = p
        self.init_vals = []
        self.q = []
        self.n = []
        self.np = []
        self.dn = [0.0, p / 2.0, p, (1.0 + p) / 2.0, 1.0]

    def update(self, x: float):
        if len(self.init_vals) < 5:
            self.init_vals.append(x)
            if len(self.init_vals) == 5:
                self.q = sorted(self.init_vals)
                self.n = [1, 2, 3, 4, 5]
                self.np = [1.0, 1.0 + 2 * self.p, 1.0 + 4 * self.p, 3.0 + 2 * self.p, 5.0]
            return
        if x < self.q[0]:
            self.q[0] = x
            k = 0
        elif x < self.q[1]:
            k = 0
        elif x < self.q[2]:
            k = 1
        elif x < self.q[3]:
            k = 2
        elif x <= self.q[4]:
            k = 3
        else:
            self.q[4] = x
            k = 3
        for i in range(k + 1, 5):
            self.n[i] += 1
        for i in range(5):
            self.np[i] += self.dn[i]
        for i in range(1, 4):
            d = self.np[i] - self.n[i]
            if (d >= 1.0 and self.n[i + 1] - self.n[i] > 1) or (d <= -1.0 and self.n[i - 1] - self.n[i] < -1):
                ds = 1 if d > 0 else -1
                q_par = self._parabolic(i, ds)
                if self.q[i - 1] < q_par < self.q[i + 1]:
                    self.q[i] = q_par
                else:
                    self.q[i] = self._linear(i, ds)
                self.n[i] += ds

    def _parabolic(self, i: int, d: int) -> float:
        n_im1, n_i, n_ip1 = self.n[i - 1], self.n[i], self.n[i + 1]
        q_im1, q_i, q_ip1 = self.q[i - 1], self.q[i], self.q[i + 1]
        term1 = (n_i - n_im1 + d) * (q_ip1 - q_i) / (n_ip1 - n_i)
        term2 = (n_ip1 - n_i - d) * (q_i - q_im1) / (n_i - n_im1)
        return q_i + (d / (n_ip1 - n_im1)) * (term1 + term2)

    def _linear(self, i: int, d: int) -> float:
        return self.q[i] + d * (self.q[i + d] - self.q[i]) / (self.n[i + d] - self.n[i])

    def query(self) -> float:
        return self.q[2] if self.q else sorted(self.init_vals)[int(self.p * (len(self.init_vals) - 1))]

    def state_items(self) -> int:
        return 5 if self.q else len(self.init_vals)


class ReservoirQuantile:
    def __init__(self, k: int, rng: random.Random):
        self.k = k
        self.rng = rng
        self.buf = []
        self.seen = 0

    def update(self, x: float):
        self.seen += 1
        if len(self.buf) < self.k:
            self.buf.append(x)
        else:
            j = self.rng.randrange(self.seen)
            if j < self.k:
                self.buf[j] = x

    def query(self, p: float) -> float:
        s = sorted(self.buf)
        idx = min(len(s) - 1, max(0, int(round(p * (len(s) - 1)))))
        return s[idx]

    def state_items(self) -> int:
        return len(self.buf)


class GKQuantile:
    """Simplified Greenwald-Khanna (2001) epsilon-approximate quantile summary."""
    def __init__(self, eps: float = 0.005):
        self.eps = eps
        self.tuples = []  # [v, g, delta]
        self.n = 0
        self.compress_interval = max(32, int(1.0 / (2.0 * eps)))

    def update(self, x: float):
        self.n += 1
        if not self.tuples:
            self.tuples.append([x, 1, 0])
            return
        # Binary search insertion
        lo, hi = 0, len(self.tuples)
        while lo < hi:
            mid = (lo + hi) // 2
            if self.tuples[mid][0] < x:
                lo = mid + 1
            else:
                hi = mid
        if lo == 0 or lo == len(self.tuples):
            delta = 0
        else:
            delta = max(0, int(math.floor(2.0 * self.eps * self.n)) - 1)
        self.tuples.insert(lo, [x, 1, delta])
        if self.n % self.compress_interval == 0:
            self._compress()

    def _compress(self):
        limit = int(math.floor(2.0 * self.eps * self.n))
        i = len(self.tuples) - 2
        while i >= 1:
            if self.tuples[i][1] + self.tuples[i + 1][1] + self.tuples[i + 1][2] <= limit:
                self.tuples[i + 1][1] += self.tuples[i][1]
                del self.tuples[i]
            i -= 1

    def query(self, p: float) -> float:
        target = p * self.n
        margin = self.eps * self.n
        r = 0
        for idx, (v, g, d) in enumerate(self.tuples):
            r += g
            if r + d > target + margin:
                return self.tuples[idx - 1][0] if idx > 0 else v
        return self.tuples[-1][0]

    def state_items(self) -> int:
        return len(self.tuples)


def gen_stream(mode: str, n: int, seed: int):
    rng = random.Random(seed)
    if mode == "stationary_lognormal":
        return [math.exp(rng.gauss(0.0, 0.7)) for _ in range(n)]
    if mode == "nonstationary_shift":
        half = n // 2
        return [rng.gauss(10.0, 1.5) for _ in range(half)] + [rng.gauss(28.0, 2.5) for _ in range(n - half)]
    raise ValueError(mode)


def exact_quantile(data, p: float) -> float:
    s = sorted(data)
    idx = min(len(s) - 1, max(0, int(round(p * (len(s) - 1)))))
    return s[idx]


def run_experiment():
    n_stream = 12000
    p_target = 0.95
    modes = ["stationary_lognormal", "nonstationary_shift"]
    out = {"seeds": SEEDS, "n_stream": n_stream, "p_target": p_target, "regimes": {}}

    for mode in modes:
        metrics = {m: {"rel_err": [], "ms": [], "state_items": []} for m in ["P2", "Reservoir512", "GK_0.005", "ExactSort"]}
        for sd in SEEDS:
            data = gen_stream(mode, n_stream, sd)
            t0 = time.perf_counter()
            truth = exact_quantile(data, p_target)
            t_exact = (time.perf_counter() - t0) * 1000.0
            metrics["ExactSort"]["rel_err"].append(0.0)
            metrics["ExactSort"]["ms"].append(t_exact)
            metrics["ExactSort"]["state_items"].append(len(data))

            # P2
            t0 = time.perf_counter()
            p2 = PSquareQuantile(p_target)
            for x in data:
                p2.update(x)
            est_p2 = p2.query()
            metrics["P2"]["ms"].append((time.perf_counter() - t0) * 1000.0)
            metrics["P2"]["rel_err"].append(abs(est_p2 - truth) / abs(truth))
            metrics["P2"]["state_items"].append(p2.state_items())

            # Reservoir 512
            t0 = time.perf_counter()
            res = ReservoirQuantile(512, random.Random(sd + 7000))
            for x in data:
                res.update(x)
            est_res = res.query(p_target)
            metrics["Reservoir512"]["ms"].append((time.perf_counter() - t0) * 1000.0)
            metrics["Reservoir512"]["rel_err"].append(abs(est_res - truth) / abs(truth))
            metrics["Reservoir512"]["state_items"].append(res.state_items())

            # GK
            t0 = time.perf_counter()
            gk = GKQuantile(0.005)
            for x in data:
                gk.update(x)
            est_gk = gk.query(p_target)
            metrics["GK_0.005"]["ms"].append((time.perf_counter() - t0) * 1000.0)
            metrics["GK_0.005"]["rel_err"].append(abs(est_gk - truth) / abs(truth))
            metrics["GK_0.005"]["state_items"].append(gk.state_items())

        summary = {}
        for m, d in metrics.items():
            summary[m] = {
                "mean_rel_err": sum(d["rel_err"]) / len(SEEDS),
                "max_rel_err": max(d["rel_err"]),
                "mean_ms": sum(d["ms"]) / len(SEEDS),
                "mean_state_items": sum(d["state_items"]) / len(SEEDS),
            }
        tests = {
            "P2_vs_Reservoir512_err": paired_t_df11(metrics["P2"]["rel_err"], metrics["Reservoir512"]["rel_err"]),
            "P2_vs_GK_err": paired_t_df11(metrics["P2"]["rel_err"], metrics["GK_0.005"]["rel_err"]),
            "P2_vs_GK_ms": paired_t_df11(metrics["P2"]["ms"], metrics["GK_0.005"]["ms"]),
        }
        out["regimes"][mode] = {"summary": summary, "paired_t": tests}

    stat_p2_err = out["regimes"]["stationary_lognormal"]["summary"]["P2"]["mean_rel_err"]
    shift_p2_err = out["regimes"]["nonstationary_shift"]["summary"]["P2"]["mean_rel_err"]
    if stat_p2_err <= 0.02 and shift_p2_err > 0.02:
        verdict = "有条件成立"
        reason = (f"P2 achieves {stat_p2_err*100:.2f}% mean relative error (<=2%) with 5 scalars on stationary lognormal streams, "
                  f"but degrades to {shift_p2_err*100:.2f}% under mid-stream regime shift where GK/Reservoir remain bounded.")
    elif stat_p2_err <= 0.02 and shift_p2_err <= 0.02:
        verdict = "成立"
        reason = f"P2 stays <=2% error across both stationary ({stat_p2_err*100:.2f}%) and shifted ({shift_p2_err*100:.2f}%) regimes."
    else:
        verdict = "已否证"
        reason = f"P2 exceeded 2% error even on stationary streams ({stat_p2_err*100:.2f}%)."

    out["verdict"] = verdict
    out["verdict_reason"] = reason

    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.4), dpi=160, constrained_layout=True)
    methods = ["P2", "Reservoir512", "GK_0.005", "ExactSort"]
    colors = ["#0284c7", "#f59e0b", "#10b981", "#64748b"]

    x_pos = range(len(methods))
    w = 0.36
    stat_errs = [out["regimes"]["stationary_lognormal"]["summary"][m]["mean_rel_err"] * 100 for m in methods]
    shift_errs = [out["regimes"]["nonstationary_shift"]["summary"][m]["mean_rel_err"] * 100 for m in methods]
    axes[0].bar([x - w/2 for x in x_pos], stat_errs, width=w, label="Stationary LogNormal", color="#0284c7")
    axes[0].bar([x + w/2 for x in x_pos], shift_errs, width=w, label="Non-Stationary Shift", color="#ef4444")
    axes[0].axhline(2.0, color="#334155", linestyle="--", linewidth=1.1, label="2% Error Threshold")
    axes[0].set_xticks(list(x_pos))
    axes[0].set_xticklabels(methods, fontsize=9)
    axes[0].set_ylabel("Mean Relative Error (%)")
    axes[0].set_title("p=0.95 Quantile Error (12 Seeds, N=12,000)")
    axes[0].legend(fontsize=8, loc="upper right")
    axes[0].grid(axis="y", alpha=0.3)

    state_vals = [out["regimes"]["stationary_lognormal"]["summary"][m]["mean_state_items"] for m in methods]
    bars = axes[1].bar(methods, state_vals, color=colors)
    axes[1].set_yscale("log")
    axes[1].set_ylabel("Stored State Items (log scale)")
    axes[1].set_title("Memory Footprint Comparison")
    axes[1].grid(axis="y", alpha=0.3)
    for b, v in zip(bars, state_vals):
        axes[1].text(b.get_x() + b.get_width()/2, v * 1.18, f"{int(round(v))}", ha="center", va="bottom", fontsize=8.5)
    axes[1].set_ylim(1, max(state_vals) * 3.2)

    fig.suptitle("P2 (Jain-Chlamtac) vs Reservoir, GK & Exact Sort", fontsize=11.5, fontweight="bold")
    fig.savefig(base / "benchmark_plot.png")
    plt.close(fig)

    print(f"PASS P11 verdict={verdict} | stat_P2_err={stat_p2_err*100:.2f}% | shift_P2_err={shift_p2_err*100:.2f}%")


if __name__ == "__main__":
    run_experiment()
