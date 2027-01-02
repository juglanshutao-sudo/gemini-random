import { generateCurve, averageStepJump } from "./src/curves.js";

const kEl = document.getElementById("kind");
const oEl = document.getElementById("ord");
const ordValEl = document.getElementById("ordVal");
const ordHintEl = document.getElementById("ordHint");
const outEl = document.getElementById("out");
const infoEl = document.getElementById("info");
const plateTitleEl = document.getElementById("plateTitle");
const toggleJumpsEl = document.getElementById("toggleJumps");
const toggleGridEl = document.getElementById("toggleGrid");
const traceBtn = document.getElementById("traceBtn");
const exportSvgBtn = document.getElementById("exportSvgBtn");

const statGrid = document.getElementById("statGrid");
const statVertices = document.getElementById("statVertices");
const statSegments = document.getElementById("statSegments");
const statMeanJump = document.getElementById("statMeanJump");
const statMaxJump = document.getElementById("statMaxJump");
const statJumps = document.getElementById("statJumps");
const curveNote = document.getElementById("curveNote");

const META = {
  hilbert: {
    label: "Hilbert Curve",
    maxOrder: 5,
    note: "Hilbert maps a 1D index to a 2D dyadic grid with every consecutive step at exact Manhattan distance 1, preserving spatial locality across cache lines and quadtrees.",
  },
  peano: {
    label: "Peano Curve",
    maxOrder: 3,
    note: "Peano recursively subdivides into 3×3 triadic blocks while maintaining exact L1 = 1 continuity between every pair of consecutive vertices.",
  },
  morton: {
    label: "Morton / Z-Order Curve",
    maxOrder: 5,
    note: "Morton interleaves x and y bits for O(1) indexing, producing diagonal and cross-quadrant jumps (highlighted in vermilion) where L1 distance exceeds 1.",
  },
};

const prefersReducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let traceActive = false;
let rafId = null;
let currentSvgMarkup = "";

function cancelTrace() {
  if (rafId !== null) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
}

function lerpColor(t) {
  // Prussian blue gradient: #3b82f6 -> #1e40af -> #172554
  const r = Math.round(59 + (23 - 59) * t);
  const g = Math.round(130 + (37 - 130) * t);
  const b = Math.round(246 + (84 - 246) * t);
  return `rgb(${r},${g},${b})`;
}

function computeStats(pts) {
  let maxJump = 0;
  let jumpCount = 0;
  for (let i = 1; i < pts.length; i++) {
    const d = Math.abs(pts[i][0] - pts[i - 1][0]) + Math.abs(pts[i][1] - pts[i - 1][1]);
    if (d > maxJump) maxJump = d;
    if (d > 1) jumpCount++;
  }
  return {
    meanJump: averageStepJump(pts),
    maxJump,
    jumpCount,
  };
}

function buildCartographicSVG(n, pts, visibleCount, showJumps, showGrid) {
  const size = 480;
  const pad = 26;
  const scale = (size - 2 * pad) / Math.max(1, n - 1);
  const strokeW = n >= 27 ? 1.5 : (n >= 16 ? 1.9 : 2.5);
  const parts = [];

  parts.push(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" role="img" aria-label="Space-filling curve plate">`,
    `<rect width="${size}" height="${size}" fill="#faf9f5"/>`,
    `<rect x="10" y="10" width="${size - 20}" height="${size - 20}" fill="none" stroke="#d4d1c7" stroke-width="1"/>`
  );

  if (showGrid && n <= 32) {
    parts.push(`<g stroke="#e3e0d6" stroke-width="0.75">`);
    for (let i = 0; i < n; i++) {
      const pos = (pad + i * scale).toFixed(1);
      parts.push(`<line x1="${pos}" y1="${pad}" x2="${pos}" y2="${size - pad}"/>`);
      parts.push(`<line x1="${pad}" y1="${pos}" x2="${size - pad}" y2="${pos}"/>`);
    }
    parts.push(`</g>`);
  }

  const limit = Math.min(pts.length, Math.max(1, visibleCount));
  const totalSegs = Math.max(1, pts.length - 1);

  // Batch continuous bands for crisp rendering & smaller DOM when high order
  const bands = n >= 32 ? 16 : 24;
  for (let i = 1; i < limit; i++) {
    const [x0, y0] = pts[i - 1];
    const [x1, y1] = pts[i];
    const l1 = Math.abs(x1 - x0) + Math.abs(y1 - y0);
    const sx0 = (pad + x0 * scale).toFixed(1);
    const sy0 = (pad + y0 * scale).toFixed(1);
    const sx1 = (pad + x1 * scale).toFixed(1);
    const sy1 = (pad + y1 * scale).toFixed(1);

    if (showJumps && l1 > 1) {
      parts.push(`<line x1="${sx0}" y1="${sy0}" x2="${sx1}" y2="${sy1}" stroke="#dc2626" stroke-width="${(strokeW * 1.1).toFixed(2)}" stroke-dasharray="4 2" opacity="0.88"/>`);
    } else {
      const bucket = Math.floor((i / totalSegs) * bands) / bands;
      parts.push(`<line x1="${sx0}" y1="${sy0}" x2="${sx1}" y2="${sy1}" stroke="${lerpColor(bucket)}" stroke-width="${strokeW}" stroke-linecap="round"/>`);
    }
  }

  // Origin & terminus markers
  if (pts.length > 0) {
    const [ox, oy] = pts[0];
    const [ex, ey] = pts[limit - 1];
    const r = n >= 27 ? 3.2 : 4.6;
    parts.push(`<circle cx="${(pad + ox * scale).toFixed(1)}" cy="${(pad + oy * scale).toFixed(1)}" r="${r}" fill="#1e40af" stroke="#faf9f5" stroke-width="1.2"/>`);
    parts.push(`<circle cx="${(pad + ex * scale).toFixed(1)}" cy="${(pad + ey * scale).toFixed(1)}" r="${r}" fill="#dc2626" stroke="#faf9f5" stroke-width="1.2"/>`);
  }

  parts.push(`</svg>`);
  return parts.join("");
}

function update() {
  cancelTrace();
  const k = kEl.value;
  const meta = META[k];
  const rawOrd = parseInt(oEl.value, 10);
  const ord = Math.min(rawOrd, meta.maxOrder);

  oEl.max = String(meta.maxOrder);
  if (rawOrd > meta.maxOrder) {
    oEl.value = String(ord);
  }
  ordValEl.textContent = String(ord);
  ordHintEl.textContent = k === "peano"
    ? "Peano is capped at k = 3 (27×27, 729 vertices) for legibility."
    : `Dyadic orders 1–5 supported (up to 32×32, 1,024 vertices).`;

  const { n, pts } = generateCurve(k, ord);
  const stats = computeStats(pts);

  plateTitleEl.textContent = `${meta.label} · Order ${ord}`;
  infoEl.textContent = `Grid ${n}x${n} | Mean L1 Jump = ${stats.meanJump.toFixed(3)}`;
  statGrid.textContent = `${n} × ${n}`;
  statVertices.textContent = pts.length.toLocaleString("en-US");
  statSegments.textContent = Math.max(0, pts.length - 1).toLocaleString("en-US");
  statMeanJump.textContent = stats.meanJump.toFixed(3);
  statMaxJump.textContent = String(stats.maxJump);
  statJumps.textContent = stats.jumpCount.toLocaleString("en-US");
  statJumps.classList.toggle("has-jumps", stats.jumpCount > 0);
  curveNote.textContent = meta.note;

  const showJumps = toggleJumpsEl.checked;
  const showGrid = toggleGridEl.checked;

  if (!traceActive || prefersReducedMotion) {
    currentSvgMarkup = buildCartographicSVG(n, pts, pts.length, showJumps, showGrid);
    outEl.innerHTML = currentSvgMarkup;
    return;
  }

  let cursor = 1;
  const stepSize = Math.max(1, Math.ceil(pts.length / 80));
  function tick() {
    cursor = Math.min(pts.length, cursor + stepSize);
    currentSvgMarkup = buildCartographicSVG(n, pts, cursor, showJumps, showGrid);
    outEl.innerHTML = currentSvgMarkup;
    if (cursor < pts.length) {
      rafId = requestAnimationFrame(tick);
    } else {
      rafId = null;
    }
  }
  rafId = requestAnimationFrame(tick);
}

kEl.addEventListener("change", update);
oEl.addEventListener("input", update);
toggleJumpsEl.addEventListener("change", update);
toggleGridEl.addEventListener("change", update);

traceBtn.addEventListener("click", () => {
  traceActive = !traceActive;
  traceBtn.setAttribute("aria-pressed", traceActive ? "true" : "false");
  update();
});

exportSvgBtn.addEventListener("click", () => {
  if (!currentSvgMarkup) return;
  const blob = new Blob([currentSvgMarkup], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${kEl.value}-order-${oEl.value}.svg`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

update();
