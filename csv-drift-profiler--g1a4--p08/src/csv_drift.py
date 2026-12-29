#!/usr/bin/env python3
"""Zero-Server CLI Dataset Version Diff & Outlier-Robust Statistical Drift Profiler.
Directly addresses evidently#1962 (a single extreme outlier in candidate data masking
obvious N(0,1) vs N(1,1) drift under naive min-max binning) by using baseline-quantile
bin edges with open-ended (-inf, +inf) tails + two-sample KS test + JS divergence.
"""
from __future__ import annotations
import argparse, csv, html, json, math, pathlib, sys
import numpy as np
from scipy.stats import ks_2samp


def load_csv(path: pathlib.Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        r = csv.DictReader(fh)
        cols = list(r.fieldnames or [])
        rows = list(r)
    return cols, rows


def try_float_array(vals: list[str]) -> tuple[np.ndarray, int]:
    nums, nulls = [], 0
    for v in vals:
        s = (v or "").strip()
        if s == "" or s.lower() in ("na", "nan", "null", "none"):
            nulls += 1
            continue
        try:
            f = float(s)
            if math.isfinite(f):
                nums.append(f)
            else:
                nulls += 1
        except ValueError:
            return np.array([], dtype=np.float64), -1  # non-numeric column
    return np.array(nums, dtype=np.float64), nulls


def quantile_psi(base: np.ndarray, cand: np.ndarray, n_bins: int = 10) -> float:
    """Outlier-robust PSI using baseline quantile cutpoints + (-inf,+inf) tails.
    V2 fix: explicit constant-baseline check (exact-match mass diff) & renormalized smoothed probs."""
    if float(np.ptp(base)) == 0.0:
        c_val = float(base[0])
        same_frac = float(np.mean(np.isclose(cand, c_val, rtol=0.0, atol=1e-12)))
        if same_frac >= 1.0 - 1e-12:
            return 0.0
        eps = 1e-6
        bp = np.array([1.0 - eps, eps]); cp = np.array([max(same_frac, eps), max(1.0 - same_frac, eps)])
        bp /= bp.sum(); cp /= cp.sum()
        return float(np.sum((cp - bp) * np.log(cp / bp)))
    qs = np.linspace(0.0, 1.0, n_bins + 1)[1:-1]
    edges = np.unique(np.quantile(base, qs))
    full_edges = np.concatenate(([-np.inf], edges, [np.inf]))
    b_cnt, _ = np.histogram(base, bins=full_edges)
    c_cnt, _ = np.histogram(cand, bins=full_edges)
    eps = 1e-6
    bp = b_cnt / max(len(base), 1) + eps
    cp = c_cnt / max(len(cand), 1) + eps
    bp /= bp.sum()
    cp /= cp.sum()
    return float(np.sum((cp - bp) * np.log(cp / bp)))


def categorical_jsd(base_vals: list[str], cand_vals: list[str]) -> float:
    keys = set(base_vals) | set(cand_vals)
    if not keys:
        return 0.0
    nb, nc = max(len(base_vals), 1), max(len(cand_vals), 1)
    bc, cc = {}, {}
    for v in base_vals: bc[v] = bc.get(v, 0) + 1
    for v in cand_vals: cc[v] = cc.get(v, 0) + 1
    eps = 1e-9
    p = np.array([bc.get(k, 0) / nb for k in keys], dtype=np.float64)
    q = np.array([cc.get(k, 0) / nc for k in keys], dtype=np.float64)
    m = 0.5 * (p + q)
    kl_pm = np.sum(np.where(p > 0, p * np.log2((p + eps) / (m + eps)), 0.0))
    kl_qm = np.sum(np.where(q > 0, q * np.log2((q + eps) / (m + eps)), 0.0))
    return float(0.5 * (kl_pm + kl_qm))


def profile_drift(base_path: pathlib.Path, cand_path: pathlib.Path, psi_thresh: float = 0.2, jsd_thresh: float = 0.15, pk_col: str | None = None) -> dict:
    b_cols, b_rows = load_csv(base_path)
    c_cols, c_rows = load_csv(cand_path)
    schema = {
        "added_columns": [c for c in c_cols if c not in b_cols],
        "removed_columns": [c for c in b_cols if c not in c_cols],
        "shared_columns": [c for c in b_cols if c in c_cols],
        "base_rows": len(b_rows),
        "cand_rows": len(c_rows),
    }
    pk_dups = None
    if pk_col and pk_col in c_cols:
        vals = [r[pk_col] for r in c_rows]
        pk_dups = len(vals) - len(set(vals))

    col_reports = []
    any_alert = bool(schema["removed_columns"] or (pk_dups and pk_dups > 0))
    for col in schema["shared_columns"]:
        bv = [r[col] for r in b_rows]
        cv = [r[col] for r in c_rows]
        bn, b_null = try_float_array(bv)
        cn, c_null = try_float_array(cv)
        if b_null >= 0 and c_null >= 0 and len(bn) > 1 and len(cn) > 1:
            psi = quantile_psi(bn, cn)
            ks_stat, ks_p = ks_2samp(bn, cn)
            alert = psi >= psi_thresh
            if alert: any_alert = True
            col_reports.append({
                "column": col, "kind": "numeric",
                "base_null_rate": b_null / max(len(bv), 1), "cand_null_rate": c_null / max(len(cv), 1),
                "base_mean": float(np.mean(bn)), "cand_mean": float(np.mean(cn)),
                "base_p50": float(np.median(bn)), "cand_p50": float(np.median(cn)),
                "psi": psi, "ks_stat": float(ks_stat), "ks_pvalue": float(ks_p),
                "status": "DRIFT" if alert else "OK",
            })
        else:
            b_clean = [v.strip() for v in bv if v.strip() != ""]
            c_clean = [v.strip() for v in cv if v.strip() != ""]
            jsd = categorical_jsd(b_clean, c_clean)
            alert = jsd >= jsd_thresh
            if alert: any_alert = True
            col_reports.append({
                "column": col, "kind": "categorical",
                "base_null_rate": (len(bv) - len(b_clean)) / max(len(bv), 1),
                "cand_null_rate": (len(cv) - len(c_clean)) / max(len(cv), 1),
                "base_unique": len(set(b_clean)), "cand_unique": len(set(c_clean)),
                "jsd": jsd, "status": "DRIFT" if alert else "OK",
            })

    return {"schema": schema, "pk_duplicates": pk_dups, "columns": col_reports, "passed": not any_alert}


def render_html(report: dict) -> str:
    rows_html = []
    for c in report["columns"]:
        metric = f"PSI={c['psi']:.3f}, KS={c['ks_stat']:.3f} (p={c['ks_pvalue']:.2e})" if c["kind"] == "numeric" else f"JSD={c['jsd']:.3f} (uniq {c['base_unique']}→{c['cand_unique']})"
        cls = "drift" if c["status"] == "DRIFT" else "ok"
        rows_html.append(f"<tr><td><strong>{html.escape(c['column'])}</strong></td><td>{c['kind']}</td><td>{c['base_null_rate']:.1%} → {c['cand_null_rate']:.1%}</td><td>{metric}</td><td class='{cls}'>{c['status']}</td></tr>")
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>CSV Drift Audit Report</title>
<style>body{{font-family:system-ui,sans-serif;background:#0f1419;color:#e6edf3;padding:28px;max-width:980px;margin:0 auto}}table{{width:100%;border-collapse:collapse;margin-top:16px}}th,td{{padding:10px;border-bottom:1px solid #263340;text-align:left}}.drift{{color:#ef4444;font-weight:700}}.ok{{color:#34d399;font-weight:700}}</style></head>
<body><h1>CSV Drift Profiler · 静态审计报告</h1>
<p>基线行数: {report['schema']['base_rows']} | 候选行数: {report['schema']['cand_rows']} | 门禁结果: <strong class="{'ok' if report['passed'] else 'drift'}">{'PASS' if report['passed'] else 'DRIFT DETECTED'}</strong></p>
<table><thead><tr><th>列</th><th>类型</th><th>空值率</th><th>统计漂移指标</th><th>状态</th></tr></thead><tbody>{''.join(rows_html)}</tbody></table></body></html>"""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("baseline", type=pathlib.Path)
    p.add_argument("candidate", type=pathlib.Path)
    p.add_argument("--psi-threshold", type=float, default=0.2)
    p.add_argument("--pk", default=None)
    p.add_argument("--html-out", type=pathlib.Path, default=None)
    p.add_argument("--json-out", type=pathlib.Path, default=None)
    args = p.parse_args()
    rep = profile_drift(args.baseline, args.candidate, psi_thresh=args.psi_threshold, pk_col=args.pk)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    if args.html_out:
        args.html_out.parent.mkdir(parents=True, exist_ok=True)
        args.html_out.write_text(render_html(rep), encoding="utf-8")
    print(json.dumps(rep, indent=2))
    sys.exit(0 if rep["passed"] else 1)

if __name__ == "__main__":
    main()
