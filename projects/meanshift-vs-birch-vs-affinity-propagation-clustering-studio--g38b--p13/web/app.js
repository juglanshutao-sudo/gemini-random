const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const alg = document.getElementById("alg");
const palette = ["#38bdf8", "#fb923c", "#34d399", "#f472b6", "#a78bfa", "#facc15"];
const centers = [[220, 170], [540, 180], [380, 340]];
const pts = [];
let s = 42;
function rand() { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }
for (let c = 0; c < 3; c++) {
  for (let i = 0; i < 30; i++) {
    const a = rand() * Math.PI * 2, r = (rand() + rand()) * 38;
    pts.push([centers[c][0] + Math.cos(a) * r, centers[c][1] + Math.sin(a) * r]);
  }
}

function runMeanShift(h) {
  let sh = pts.map(p => [p[0], p[1]]);
  for (let it = 0; it < 20; it++) {
    sh = sh.map(p => {
      let sx = 0, sy = 0, sw = 0;
      for (const q of pts) {
        const d2 = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2;
        const w = Math.exp(-d2 / (2 * h * h));
        sx += w * q[0]; sy += w * q[1]; sw += w;
      }
      return [sx / sw, sy / sw];
    });
  }
  const modes = [];
  return sh.map(p => {
    for (let i = 0; i < modes.length; i++) {
      if (Math.hypot(p[0] - modes[i][0], p[1] - modes[i][1]) < h * 0.6) return i;
    }
    modes.push(p);
    return modes.length - 1;
  });
}

function runBirch(thresh) {
  const cfs = [];
  for (const [x, y] of pts) {
    let best = -1, bd = Infinity;
    for (let i = 0; i < cfs.length; i++) {
      const cx = cfs[i].sx / cfs[i].n, cy = cfs[i].sy / cfs[i].n;
      const d = Math.hypot(x - cx, y - cy);
      if (d < bd) { bd = d; best = i; }
    }
    if (best !== -1 && bd <= thresh) {
      cfs[best].n++; cfs[best].sx += x; cfs[best].sy += y;
    } else {
      cfs.push({ n: 1, sx: x, sy: y });
    }
  }
  return pts.map(([x, y]) => {
    let best = 0, bd = Infinity;
    for (let i = 0; i < cfs.length; i++) {
      const d = Math.hypot(x - cfs[i].sx / cfs[i].n, y - cfs[i].sy / cfs[i].n);
      if (d < bd) { bd = d; best = i; }
    }
    return best;
  });
}

function runAffinity() {
  const n = pts.length;
  const S = Array.from({ length: n }, (_, i) => Array.from({ length: n }, (_, j) => -((pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2)));
  const flat = S.flat().sort((a, b) => a - b);
  const pref = flat[Math.floor(flat.length * 0.25)];
  for (let i = 0; i < n; i++) S[i][i] = pref;
  const R = Array.from({ length: n }, () => new Float64Array(n));
  const A = Array.from({ length: n }, () => new Float64Array(n));
  for (let it = 0; it < 25; it++) {
    for (let i = 0; i < n; i++) {
      let m1 = -Infinity, m2 = -Infinity, idx1 = 0;
      for (let k = 0; k < n; k++) {
        const v = A[i][k] + S[i][k];
        if (v > m1) { m2 = m1; m1 = v; idx1 = k; } else if (v > m2) m2 = v;
      }
      for (let k = 0; k < n; k++) R[i][k] = 0.7 * R[i][k] + 0.3 * (S[i][k] - (k === idx1 ? m2 : m1));
    }
    for (let k = 0; k < n; k++) {
      let sum = 0;
      for (let i = 0; i < n; i++) if (i !== k && R[i][k] > 0) sum += R[i][k];
      for (let i = 0; i < n; i++) {
        const val = i === k ? sum : Math.min(0, R[k][k] + sum - Math.max(0, R[i][k]));
        A[i][k] = 0.7 * A[i][k] + 0.3 * val;
      }
    }
  }
  const ex = [];
  for (let i = 0; i < n; i++) if (A[i][i] + R[i][i] > 0) ex.push(i);
  if (ex.length === 0) return pts.map(() => 0);
  return pts.map((_, i) => {
    let best = 0, bv = -Infinity;
    for (let j = 0; j < ex.length; j++) if (S[i][ex[j]] > bv) { bv = S[i][ex[j]]; best = j; }
    return best;
  });
}

function render() {
  const mode = alg.value;
  const labels = mode === "ms" ? runMeanShift(75) : (mode === "birch" ? runBirch(110) : runAffinity());
  ctx.fillStyle = "#020617"; ctx.fillRect(0, 0, cv.width, cv.height);
  for (let i = 0; i < pts.length; i++) {
    ctx.fillStyle = palette[labels[i] % palette.length];
    ctx.beginPath(); ctx.arc(pts[i][0], pts[i][1], 4.5, 0, Math.PI * 2); ctx.fill();
  }
  const k = new Set(labels).size;
  ctx.fillStyle = "#e2e8f0"; ctx.font = "14px system-ui";
  ctx.fillText(alg.options[alg.selectedIndex].text + " — " + k + " clusters discovered", 16, 26);
}
alg.addEventListener("change", render);
render();
