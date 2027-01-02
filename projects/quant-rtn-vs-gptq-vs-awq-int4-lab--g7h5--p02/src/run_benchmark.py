import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def quant_dequant_group(W, bits, group_size=None):
    qmax = (1 << (bits - 1)) - 1
    d_out, d_in = W.shape
    if group_size is None:
        s = np.max(np.abs(W), axis=1, keepdims=True) / max(qmax, 1)
        s = np.maximum(s, 1e-12)
        return np.clip(np.round(W / s), -qmax, qmax) * s
    Wq = np.empty_like(W)
    for g0 in range(0, d_in, group_size):
        g1 = min(g0 + group_size, d_in)
        blk = W[:, g0:g1]
        s = np.max(np.abs(blk), axis=1, keepdims=True) / max(qmax, 1)
        s = np.maximum(s, 1e-12)
        Wq[:, g0:g1] = np.clip(np.round(blk / s), -qmax, qmax) * s
    return Wq

def awq_quant(W, X_cal, bits, group_size=64):
    act_scale = np.maximum(np.mean(np.abs(X_cal), axis=0), 1e-6)
    Y_ref = X_cal @ W.T
    best_mse = float("inf")
    best_Wq = None
    for alpha in np.linspace(0.0, 1.0, 11):
        s = act_scale ** alpha
        s = s / np.sqrt(np.max(s) * np.min(s))
        Wq = quant_dequant_group(W * s[None, :], bits, group_size) / s[None, :]
        mse = float(np.mean((X_cal @ Wq.T - Y_ref) ** 2))
        if mse < best_mse:
            best_mse = mse
            best_Wq = Wq
    return best_Wq

def gptq_cholesky_inv(H):
    # Exact upper-triangular Cholesky factor R of H^{-1} such that R.T @ R = H^{-1}
    return np.linalg.cholesky(np.linalg.inv(H)).T

def gptq_quant(W, X_cal, bits, group_size=64, damp=0.01):
    # Exact GPTQ (Frantar et al., ICLR 2023) with R.T @ R = H^{-1}
    d_out, d_in = W.shape
    N = X_cal.shape[0]
    H = (2.0 / N) * (X_cal.T @ X_cal)
    diag_mean = float(np.mean(np.diag(H)))
    H[np.arange(d_in), np.arange(d_in)] += damp * max(diag_mean, 1e-6)
    R = gptq_cholesky_inv(H)  # Upper-triangular: R.T @ R = H^{-1}
    qmax = (1 << (bits - 1)) - 1
    W_work = W.copy()
    Wq = np.zeros_like(W)
    for g0 in range(0, d_in, group_size):
        g1 = min(g0 + group_size, d_in)
        blk = W_work[:, g0:g1]
        s = np.max(np.abs(blk), axis=1) / max(qmax, 1)
        s = np.maximum(s, 1e-12)
        for j in range(g0, g1):
            w_col = W_work[:, j]
            q_col = np.clip(np.round(w_col / s), -qmax, qmax) * s
            Wq[:, j] = q_col
            err = (w_col - q_col) / max(R[j, j], 1e-12)
            if j + 1 < d_in:
                W_work[:, j + 1:] -= np.outer(err, R[j, j + 1:])
    return Wq

def eval_quant(W, Wq, X):
    Y_ref = X @ W.T
    Y_q = X @ Wq.T
    rel_mse = float(np.mean((Y_q - Y_ref) ** 2) / np.mean(Y_ref ** 2))
    cos = float(np.sum(Y_q * Y_ref) / (np.linalg.norm(Y_q) * np.linalg.norm(Y_ref) + 1e-12))
    return rel_mse, cos

def _make_ar1_chol(d_in, rho=0.85):
    idx = np.arange(d_in)
    cov = rho ** np.abs(idx[:, None] - idx[None, :])
    return np.linalg.cholesky(cov)

def run_all():
    d_in, d_out, n_cal, n_test = 256, 128, 1024, 512
    seeds = list(range(10, 20))  # 10 seeds
    regimes = ["correlated_ar1", "correlated_outliers"]
    bit_list = [4, 3]
    methods = ["RTN-PerChan", "RTN-Group64", "AWQ-Group64", "GPTQ-Group64"]
    L_ar1 = _make_ar1_chol(d_in, rho=0.85)
    summary = {}

    for reg in regimes:
        summary[reg] = {}
        for bits in bit_list:
            summary[reg][str(bits)] = {}
            for m in methods:
                mses_test, mses_cal, coss, times = [], [], [], []
                for sd in seeds:
                    rng = np.random.default_rng(sd)
                    W = rng.normal(0.0, 1.0 / np.sqrt(d_in), size=(d_out, d_in))
                    X_cal = rng.normal(0.0, 1.0, size=(n_cal, d_in)) @ L_ar1.T
                    X_test = rng.normal(0.0, 1.0, size=(n_test, d_in)) @ L_ar1.T
                    if reg == "correlated_outliers":
                        out_idx = rng.choice(d_in, size=4, replace=False)
                        scales_cal = rng.uniform(12.0, 18.0, size=4)
                        # Mild calibration-to-test shift (+/-15%)
                        scales_test = scales_cal * rng.uniform(0.85, 1.15, size=4)
                        X_cal[:, out_idx] *= scales_cal
                        X_test[:, out_idx] *= scales_test
                    t0 = time.perf_counter()
                    if m == "RTN-PerChan":
                        Wq = quant_dequant_group(W, bits, None)
                    elif m == "RTN-Group64":
                        Wq = quant_dequant_group(W, bits, 64)
                    elif m == "AWQ-Group64":
                        Wq = awq_quant(W, X_cal, bits, 64)
                    else:
                        Wq = gptq_quant(W, X_cal, bits, 64)
                    dt = (time.perf_counter() - t0) * 1000.0
                    rm_t, cs_t = eval_quant(W, Wq, X_test)
                    rm_c, _ = eval_quant(W, Wq, X_cal)
                    mses_test.append(rm_t)
                    mses_cal.append(rm_c)
                    coss.append(cs_t)
                    times.append(dt)
                bpw = bits + (16.0 / d_in if m == "RTN-PerChan" else 16.0 / 64.0)
                if m == "AWQ-Group64":
                    bpw += 16.0 / d_out
                summary[reg][str(bits)][m] = {
                    "rel_mse_test_mean": float(np.mean(mses_test)),
                    "rel_mse_test_std": float(np.std(mses_test, ddof=1)),
                    "rel_mse_cal_mean": float(np.mean(mses_cal)),
                    "cos_mean": float(np.mean(coss)),
                    "bpw": round(bpw, 3),
                    "cal_ms": float(np.median(times)),
                }

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(summary, indent=2) + "\n")

    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.0), dpi=150, sharey=True)
    x = np.arange(len(methods))
    w = 0.35
    for idx, reg in enumerate(regimes):
        ax = axes[idx]
        v4 = [summary[reg]["4"][m]["rel_mse_test_mean"] for m in methods]
        e4 = [summary[reg]["4"][m]["rel_mse_test_std"] for m in methods]
        v3 = [summary[reg]["3"][m]["rel_mse_test_mean"] for m in methods]
        e3 = [summary[reg]["3"][m]["rel_mse_test_std"] for m in methods]
        ax.bar(x - w/2, v4, w, yerr=e4, capsize=3, color="#2563eb", alpha=0.88, label="INT4 (±1 SD, 10 seeds)")
        ax.bar(x + w/2, v3, w, yerr=e3, capsize=3, color="#ea580c", alpha=0.88, label="INT3 (±1 SD, 10 seeds)")
        ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(methods, rotation=14, fontsize=9)
        if idx == 0:
            ax.set_ylabel("Held-Out Output Relative MSE (Log, Shared Axis)")
        ax.set_title(f"Regime: {reg} (N_cal=1024, d_in=256)")
        ax.grid(True, axis="y", which="both", alpha=0.25)
        ax.legend(fontsize=8.5, loc="upper right")
    fig.suptitle("Post-Training Quantization (PTQ): RTN vs AWQ vs Exact Cholesky GPTQ", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "ptq_int4_benchmark.png")
    plt.close(fig)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    run_all()
