"""Bottleneck-Link Congestion Control Simulator: TCP Reno vs CUBIC (RFC 9438) vs BBRv1."""

from __future__ import annotations
import json
import math
from pathlib import Path
import numpy as np


def simulate_cc(
    algo: str,
    bw_pkts_per_rtt: float = 100.0,
    base_rtt_ms: float = 40.0,
    buffer_pkts: float = 120.0,
    random_loss: float = 0.0,
    rtts: int = 200,
    seed: int = 0,
) -> dict:
    """Discrete RTT-step bottleneck link simulator comparing Reno, CUBIC, and BBRv1."""
    rng = np.random.default_rng(seed)
    cwnd = 10.0
    ssthresh = 1e9
    w_max = 10.0
    t_since_loss = 0.0
    C_cubic = 0.4
    beta_cubic = 0.7

    # BBRv1 state
    btl_bw = bw_pkts_per_rtt * 0.5
    rt_prop = base_rtt_ms
    bbr_cycle = [1.25, 0.75, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]

    delivered_hist = []
    qdelay_hist = []
    cwnd_hist = []
    drops = 0

    for step in range(rtts):
        if algo == "bbr":
            gain = bbr_cycle[step % len(bbr_cycle)]
            send_rate = max(4.0, btl_bw * gain)
            cwnd = max(4.0, 2.0 * btl_bw * (rt_prop / base_rtt_ms))
            sent = min(cwnd, send_rate)
        else:
            sent = cwnd

        queue = max(0.0, sent - bw_pkts_per_rtt)
        cong_loss = queue > buffer_pkts
        if cong_loss:
            queue = buffer_pkts
            drops += 1
        rand_drop = bool(random_loss > 0.0 and rng.random() < (1.0 - (1.0 - random_loss) ** max(1, int(sent))))
        loss = cong_loss or rand_drop
        if rand_drop:
            drops += 1

        delivered = min(sent, bw_pkts_per_rtt) * (1.0 - (random_loss if rand_drop else 0.0))
        qdelay = (queue / bw_pkts_per_rtt) * base_rtt_ms
        rtt_now = base_rtt_ms + qdelay

        delivered_hist.append(delivered)
        qdelay_hist.append(qdelay)
        cwnd_hist.append(cwnd)

        if algo == "reno":
            if loss:
                ssthresh = max(2.0, cwnd * 0.5)
                cwnd = ssthresh
            elif cwnd < ssthresh:
                cwnd = min(ssthresh, cwnd * 2.0)
            else:
                cwnd += 1.0
        elif algo == "cubic":
            if loss:
                w_max = cwnd
                cwnd = max(2.0, cwnd * beta_cubic)
                ssthresh = cwnd
                t_since_loss = 0.0
            else:
                t_since_loss += rtt_now / 1000.0
                K = ((w_max * (1.0 - beta_cubic)) / C_cubic) ** (1.0 / 3.0)
                w_cubic = C_cubic * ((t_since_loss - K) ** 3) + w_max
                cwnd = max(cwnd + 1.0, w_cubic)
        elif algo == "bbr":
            btl_bw = max(btl_bw * 0.92, delivered)
            rt_prop = min(rt_prop, rtt_now)
        else:
            raise ValueError(f"Unknown algorithm: {algo}")

    steady = slice(rtts // 4, None)
    avg_util = float(np.mean(delivered_hist[steady]) / bw_pkts_per_rtt)
    avg_qdelay = float(np.mean(qdelay_hist[steady]))
    return {
        "algo": algo,
        "utilization": round(avg_util, 4),
        "avg_queue_delay_ms": round(avg_qdelay, 3),
        "loss_events": drops,
        "final_cwnd": round(cwnd, 2),
    }


def run_suite() -> dict:
    scenarios = {
        "deep_buffer_clean": {"buffer_pkts": 150.0, "random_loss": 0.0},
        "lossy_wireless_1pct": {"buffer_pkts": 60.0, "random_loss": 0.01},
    }
    out = {}
    for sname, cfg in scenarios.items():
        out[sname] = {a: simulate_cc(a, **cfg, seed=0) for a in ("reno", "cubic", "bbr")}
    return out


if __name__ == "__main__":
    res = run_suite()
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))
