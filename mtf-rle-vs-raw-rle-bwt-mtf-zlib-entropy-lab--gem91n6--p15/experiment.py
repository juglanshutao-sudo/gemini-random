#!/usr/bin/env python3
"""12-seed Exploratory Lab: Lossless BWT+MTF+RLE0 Pipeline vs MTF+RLE, Raw RLE & Fixed-Window LZ77."""
import json, math, random, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [9151 + i for i in range(12)]
T_CRIT = 2.201

def bwt_encode(data: bytes):
    n = len(data)
    if n == 0:
        return b"", 0
    doubled = data + data
    order = sorted(range(n), key=lambda i: doubled[i:i + n])
    primary = order.index(0)
    last = bytes(data[(i - 1) % n] for i in order)
    return primary, last

def bwt_decode(primary: int, last: bytes) -> bytes:
    n = len(last)
    counts = [0] * 256
    for b in last:
        counts[b] += 1
    starts = [0] * 256
    acc = 0
    for c in range(256):
        starts[c] = acc
        acc += counts[c]
    seen = [0] * 256
    lf = [0] * n
    for i, b in enumerate(last):
        lf[i] = starts[b] + seen[b]
        seen[b] += 1
    out = bytearray(n)
    idx = primary
    for i in range(n - 1, -1, -1):
        out[i] = last[idx]
        idx = lf[idx]
    return bytes(out)

def mtf_encode(data: bytes) -> bytes:
    sym = list(range(256))
    out = bytearray()
    for b in data:
        idx = sym.index(b)
        out.append(idx)
        if idx:
            sym.pop(idx)
            sym.insert(0, b)
    return bytes(out)

def mtf_decode(data: bytes) -> bytes:
    sym = list(range(256))
    out = bytearray()
    for idx in data:
        b = sym[idx]
        out.append(b)
        if idx:
            sym.pop(idx)
            sym.insert(0, b)
    return bytes(out)

def rle_encode(data: bytes) -> bytes:
    # PackBits-style byte-oriented RLE: control byte <128 => literal run (c+1 bytes); >=128 => repeat next byte (c-128+3) times
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        run = 1
        while i + run < n and data[i + run] == data[i] and run < 130:
            run += 1
        if run >= 3:
            out.append(128 + run - 3)
            out.append(data[i])
            i += run
        else:
            start = i
            lit = 0
            while i < n and lit < 128:
                if i + 2 < n and data[i] == data[i + 1] == data[i + 2]:
                    break
                i += 1; lit += 1
            out.append(lit - 1)
            out.extend(data[start:start + lit])
    return bytes(out)

def rle_decode(data: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        ctrl = data[i]; i += 1
        if ctrl < 128:
            cnt = ctrl + 1
            out.extend(data[i:i + cnt]); i += cnt
        else:
            cnt = ctrl - 128 + 3
            out.extend(bytes([data[i]]) * cnt); i += 1
    return bytes(out)

def bwt_mtf_rle_enc(data: bytes) -> bytes:
    prim, last = bwt_encode(data)
    comp = rle_encode(mtf_encode(last))
    return prim.to_bytes(4, "big") + comp

def bwt_mtf_rle_dec(blob: bytes) -> bytes:
    prim = int.from_bytes(blob[:4], "big")
    last = mtf_decode(rle_decode(blob[4:]))
    return bwt_decode(prim, last)

def mtf_rle_enc(data: bytes) -> bytes:
    return rle_encode(mtf_encode(data))

def mtf_rle_dec(blob: bytes) -> bytes:
    return mtf_decode(rle_decode(blob))

def lz77_enc(data: bytes, win=255) -> bytes:
    # Simple byte-aligned LZ77: flag 0 + lit byte; flag 1 + dist(1B) + len(1B)
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        best_len, best_dist = 0, 0
        start = max(0, i - win)
        # Fast anchor search on 3-byte match
        if i + 3 <= n:
            pat = data[i:i + 3]
            pos = data.find(pat, start, i)
            while pos != -1:
                ml = 3
                while i + ml < n and ml < 255 and data[pos + ml] == data[i + ml]:
                    ml += 1
                if ml > best_len:
                    best_len, best_dist = ml, i - pos
                pos = data.find(pat, pos + 1, i)
        if best_len >= 4:
            out.append(1); out.append(best_dist); out.append(best_len)
            i += best_len
        else:
            out.append(0); out.append(data[i])
            i += 1
    return bytes(out)

def lz77_dec(blob: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(blob)
    while i < n:
        flag = blob[i]; i += 1
        if flag == 0:
            out.append(blob[i]); i += 1
        else:
            dist, length = blob[i], blob[i + 1]; i += 2
            if dist == 0 or dist > len(out):
                raise ValueError(f'Invalid LZ77 back-reference dist={dist}')
            for _ in range(length):
                out.append(out[-dist])
    return bytes(out)

def gen_corpora(seed, size=2048):
    rng = random.Random(seed)
    # 1. Structured JSON/Access Logs
    lines = []
    hosts = ["api-01", "api-02", "auth-01", "worker-03"]
    paths = ["/v1/orders", "/v1/users/profile", "/healthz", "/v1/metrics"]
    while sum(len(x) for x in lines) < size:
        lines.append(f'{{"ts":1735700{rng.randint(100,999)},"host":"{rng.choice(hosts)}","path":"{rng.choice(paths)}","status":{rng.choice([200,200,200,404,500])}}}\n')
    logs = "".join(lines).encode()[:size]
    # 2. Periodic/English-like phrase text
    words = ["compression ", "transform ", "entropy ", "block ", "coding ", "burrows ", "wheeler ", "stream ", "zero "]
    text = "".join(rng.choices(words, weights=[10,8,7,6,5,4,4,3,3], k=400)).encode()[:size]
    # 3. High-entropy random bytes
    randb = bytes(rng.randrange(256) for _ in range(size))
    return {"structured_logs": logs, "english_phrases": text, "random_bytes": randb}

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    deterministic = var <= 1e-18
    t_stat = 0.0 if deterministic and abs(m) <= 1e-18 else ((-1e9 if m < 0 else 1e9) if deterministic else m / math.sqrt(var / len(d)))
    return {"mean_diff": round(m, 5), "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT}

def main():
    pipes = {
        "BWT_MTF_RLE": (bwt_mtf_rle_enc, bwt_mtf_rle_dec),
        "MTF_RLE": (mtf_rle_enc, mtf_rle_dec),
        "Raw_RLE": (rle_encode, rle_decode),
        "LZ77_W255": (lz77_enc, lz77_dec),
    }
    ratios = {c: {p: [] for p in pipes} for c in ("structured_logs", "english_phrases", "random_bytes")}
    for s in SEEDS:
        corpora = gen_corpora(s, size=2048)
        for cname, raw in corpora.items():
            for pname, (ef, df) in pipes.items():
                enc = ef(raw)
                assert df(enc) == raw, f"Lossless round-trip failed for {pname} on {cname}"
                ratios[cname][pname].append(len(enc) / len(raw))

    summary = {}
    for c in ratios:
        summary[c] = {}
        for p in pipes:
            vals = ratios[c][p]
            m = sum(vals) / len(vals)
            sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
            summary[c][p] = {"mean_ratio": round(m, 4), "std_ratio": round(sd, 4)}

    tests = {
        "logs_bwt_vs_mtfrle": paired_t(ratios["structured_logs"]["BWT_MTF_RLE"], ratios["structured_logs"]["MTF_RLE"]),
        "logs_bwt_vs_rawrle": paired_t(ratios["structured_logs"]["BWT_MTF_RLE"], ratios["structured_logs"]["Raw_RLE"]),
        "logs_bwt_vs_lz77": paired_t(ratios["structured_logs"]["BWT_MTF_RLE"], ratios["structured_logs"]["LZ77_W255"]),
        "text_bwt_vs_lz77": paired_t(ratios["english_phrases"]["BWT_MTF_RLE"], ratios["english_phrases"]["LZ77_W255"]),
        "rand_bwt_vs_rawrle": paired_t(ratios["random_bytes"]["BWT_MTF_RLE"], ratios["random_bytes"]["Raw_RLE"]),
    }

    bwt_beats_rle_on_struct = (
        summary["structured_logs"]["BWT_MTF_RLE"]["mean_ratio"] < summary["structured_logs"]["MTF_RLE"]["mean_ratio"]
        and summary["structured_logs"]["BWT_MTF_RLE"]["mean_ratio"] < summary["structured_logs"]["Raw_RLE"]["mean_ratio"]
    )
    bwt_beats_all_everywhere = all(
        all(summary[c]["BWT_MTF_RLE"]["mean_ratio"] < summary[c][b]["mean_ratio"] for b in ("MTF_RLE", "Raw_RLE", "LZ77_W255"))
        for c in ratios
    )
    if bwt_beats_all_everywhere:
        verdict = "成立"
    elif bwt_beats_rle_on_struct and summary["random_bytes"]["BWT_MTF_RLE"]["mean_ratio"] >= 1.0:
        verdict = "有条件成立"
    else:
        verdict = "部分成立"

    res = {"seeds": len(SEEDS), "block_bytes": 2048, "verdict": verdict, "summary": summary, "paired_t_tests": tests}
    Path(__file__).with_name("results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(10.5, 5.0), dpi=140)
    c_keys = ["structured_logs", "english_phrases", "random_bytes"]
    c_labels = ["Structured JSON Logs", "English Phrases", "Random Bytes"]
    p_keys = ["BWT_MTF_RLE", "MTF_RLE", "Raw_RLE", "LZ77_W255"]
    p_labels = ["BWT+MTF+RLE", "MTF+RLE", "Raw RLE", "LZ77 (W=255)"]
    cols = ["#16a34a", "#f59e0b", "#dc2626", "#2563eb"]
    width = 0.19
    for j, (pk, pl, col) in enumerate(zip(p_keys, p_labels, cols)):
        xs = [i + (j - 1.5) * width for i in range(len(c_keys))]
        ys = [summary[ck][pk]["mean_ratio"] for ck in c_keys]
        ax.bar(xs, ys, width=width, label=pl, color=col)
        for xv, yv in zip(xs, ys):
            ax.text(xv, yv + 0.04, f"{yv:.2f}", ha="center", va="bottom", fontsize=7.5)
    ax.axhline(1.0, color="#475569", linestyle="--", linewidth=1.0, label="No Compression (1.0x)")
    ax.set_xticks(range(len(c_keys))); ax.set_xticklabels(c_labels, fontsize=9.5)
    ax.set_ylabel("Compressed Size / Original Size (lower is better)")
    ax.set_title("P15 Lossless Pipeline: BWT+MTF+RLE vs MTF+RLE, Raw RLE & LZ77 (12 Seeds, 2048B)")
    ax.set_ylim(0, 2.42)
    ax.legend(fontsize=8.5, ncol=3, loc="upper left")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(Path(__file__).with_name("benchmark_plot.png"))
    plt.close(fig)
    print("P15 DONE:", verdict, json.dumps(summary, ensure_ascii=False))

if __name__ == "__main__":
    main()
