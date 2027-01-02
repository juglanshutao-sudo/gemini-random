import { bowyerWatson, verifyDelaunayInvariant } from "./src/delaunay.js";

const SVG_W = 640;
const SVG_H = 420;

const svg = document.getElementById("mesh");
const badgeEl = document.getElementById("badge");
const invStatusEl = document.getElementById("invStatus");
const statPointsEl = document.getElementById("statPoints");
const statTrisEl = document.getElementById("statTris");
const statDupsEl = document.getElementById("statDups");
const statCursorEl = document.getElementById("statCursor");

const toggleVoronoi = document.getElementById("toggleVoronoi");
const toggleCircles = document.getElementById("toggleCircles");
const toggleGrid = document.getElementById("toggleGrid");
const toggleIds = document.getElementById("toggleIds");
const undoBtn = document.getElementById("undoBtn");
const resetBtn = document.getElementById("resetBtn");
const presetButtons = Array.from(document.querySelectorAll(".preset-btn"));

let activePreset = "default";
let hoveredTriIdx = -1;
let pts = [];

function buildPreset(name) {
  if (name === "radial") {
    const out = [{ x: 320, y: 210 }];
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      out.push({ x: 320 + Math.cos(a) * 85, y: 210 + Math.sin(a) * 75 });
    }
    for (let i = 0; i < 14; i++) {
      const a = (i / 14) * Math.PI * 2 + 0.14;
      out.push({ x: 320 + Math.cos(a) * 190, y: 210 + Math.sin(a) * 145 });
    }
    return out;
  }
  if (name === "jitter") {
    const out = [];
    for (let r = 0; r < 4; r++) {
      for (let c = 0; c < 6; c++) {
        const jx = (((r * 13 + c * 7) % 11) - 5) * 4;
        const jy = (((r * 5 + c * 17) % 9) - 4) * 4;
        out.push({ x: 85 + c * 92 + (r % 2 ? 26 : 0) + jx, y: 68 + r * 92 + jy });
      }
    }
    return out;
  }
  // Original 30-point deterministic layout scaled slightly to 640x420 viewBox
  return Array.from({ length: 30 }, (_, i) => ({
    x: 60 + ((i * 97) % 520),
    y: 44 + ((i * 61) % 332),
  }));
}

function circumcenter(a, b, c) {
  const d = 2 * (a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y));
  if (Math.abs(d) < 1e-10) return null;
  const a2 = a.x * a.x + a.y * a.y;
  const b2 = b.x * b.x + b.y * b.y;
  const c2 = c.x * c.x + c.y * c.y;
  const ux = (a2 * (b.y - c.y) + b2 * (c.y - a.y) + c2 * (a.y - b.y)) / d;
  const uy = (a2 * (c.x - b.x) + b2 * (a.x - c.x) + c2 * (b.x - a.x)) / d;
  const r = Math.hypot(ux - a.x, uy - a.y);
  return { x: ux, y: uy, r };
}

function buildGridMarkup() {
  if (!toggleGrid.checked) return "";
  const lines = [];
  for (let x = 0; x <= SVG_W; x += 20) {
    const major = x % 80 === 0;
    lines.push(`<line x1="${x}" y1="0" x2="${x}" y2="${SVG_H}" stroke="${major ? "rgba(159,179,200,0.18)" : "rgba(159,179,200,0.07)"}" stroke-width="1"/>`);
  }
  for (let y = 0; y <= SVG_H; y += 20) {
    const major = y % 80 === 0;
    lines.push(`<line x1="0" y1="${y}" x2="${SVG_W}" y2="${y}" stroke="${major ? "rgba(159,179,200,0.18)" : "rgba(159,179,200,0.07)"}" stroke-width="1"/>`);
  }
  return `<g pointer-events="none">${lines.join("")}</g>`;
}

function buildVoronoiMarkup(tris, ccs) {
  if (!toggleVoronoi.checked) return "";
  const edgeToTris = new Map();
  tris.forEach(([a, b, c], ti) => {
    for (const [u, v] of [[a, b], [b, c], [c, a]]) {
      const key = u < v ? `${u},${v}` : `${v},${u}`;
      if (!edgeToTris.has(key)) edgeToTris.set(key, []);
      edgeToTris.get(key).push(ti);
    }
  });
  const segs = [];
  for (const list of edgeToTris.values()) {
    if (list.length === 2) {
      const c1 = ccs[list[0]];
      const c2 = ccs[list[1]];
      if (c1 && c2) {
        segs.push(`<line x1="${c1.x.toFixed(1)}" y1="${c1.y.toFixed(1)}" x2="${c2.x.toFixed(1)}" y2="${c2.y.toFixed(1)}" stroke="#2EC4B6" stroke-width="1.2" stroke-opacity="0.72" stroke-dasharray="4 3"/>`);
      }
    }
  }
  return `<g pointer-events="none">${segs.join("")}</g>`;
}

function render() {
  let tris = [];
  let duplicatesRemoved = 0;
  let ok = true;

  if (pts.length >= 3) {
    const res = bowyerWatson(pts);
    tris = res.tris;
    duplicatesRemoved = res.duplicatesRemoved;
    ok = verifyDelaunayInvariant(pts, tris);
  }

  const ccs = tris.map(([a, b, c]) => circumcenter(pts[a], pts[b], pts[c]));

  const circumMarkup = [];
  if (toggleCircles.checked) {
    ccs.forEach((cc) => {
      if (cc && cc.r < 900) {
        circumMarkup.push(`<circle cx="${cc.x.toFixed(1)}" cy="${cc.y.toFixed(1)}" r="${cc.r.toFixed(1)}" fill="none" stroke="#F4A261" stroke-width="0.9" stroke-opacity="0.32" stroke-dasharray="3 3"/>`);
      }
    });
  } else if (hoveredTriIdx >= 0 && ccs[hoveredTriIdx]) {
    const cc = ccs[hoveredTriIdx];
    circumMarkup.push(`<circle cx="${cc.x.toFixed(1)}" cy="${cc.y.toFixed(1)}" r="${cc.r.toFixed(1)}" fill="rgba(244,162,97,0.08)" stroke="#F4A261" stroke-width="1.4" stroke-dasharray="5 3"/>`);
    circumMarkup.push(`<circle cx="${cc.x.toFixed(1)}" cy="${cc.y.toFixed(1)}" r="3" fill="#F4A261"/>`);
  }

  const triMarkup = tris
    .map(([a, b, c], idx) => {
      const active = idx === hoveredTriIdx;
      const fill = active ? "rgba(244,162,97,0.16)" : "rgba(237,242,247,0.045)";
      const stroke = active ? "#F4A261" : "#EDF2F7";
      const sw = active ? "1.6" : "0.95";
      return `<polygon data-tri="${idx}" points="${pts[a].x.toFixed(1)},${pts[a].y.toFixed(1)} ${pts[b].x.toFixed(1)},${pts[b].y.toFixed(1)} ${pts[c].x.toFixed(1)},${pts[c].y.toFixed(1)}" fill="${fill}" stroke="${stroke}" stroke-opacity="${active ? "1" : "0.68"}" stroke-width="${sw}"/>`;
    })
    .join("");

  const ptMarkup = pts
    .map((p, i) => {
      const label = toggleIds.checked
        ? `<text x="${(p.x + 6).toFixed(1)}" y="${(p.y - 5).toFixed(1)}" fill="#9FB3C8" font-size="9" font-family="ui-monospace, Menlo, monospace" pointer-events="none">${i}</text>`
        : "";
      return `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="3.4" fill="#EDF2F7" stroke="#0D1B2A" stroke-width="1.2" pointer-events="none"/>${label}`;
    })
    .join("");

  svg.innerHTML =
    buildGridMarkup() +
    `<g>${triMarkup}</g>` +
    buildVoronoiMarkup(tris, ccs) +
    `<g pointer-events="none">${circumMarkup.join("")}</g>` +
    `<g>${ptMarkup}</g>`;

  statPointsEl.textContent = String(pts.length);
  statTrisEl.textContent = String(tris.length);
  statDupsEl.textContent = String(duplicatesRemoved);
  invStatusEl.textContent = ok ? "PASS" : "FAIL";
  invStatusEl.classList.toggle("is-fail", !ok);
  badgeEl.textContent = `Points: ${pts.length} | Triangles: ${tris.length} | Duplicates Removed: ${duplicatesRemoved} | Empty-Circumcircle Invariant: ${ok ? "PASS" : "FAIL"}`;
}

function getSvgCoords(e) {
  const r = svg.getBoundingClientRect();
  return {
    x: Math.round(((e.clientX - r.left) * SVG_W) / r.width),
    y: Math.round(((e.clientY - r.top) * SVG_H) / r.height),
  };
}

svg.addEventListener("click", (e) => {
  const pt = getSvgCoords(e);
  pts.push(pt);
  render();
});

svg.addEventListener("mousemove", (e) => {
  const pt = getSvgCoords(e);
  statCursorEl.textContent = `${pt.x}, ${pt.y}`;
  const target = e.target;
  const idx = target && target.dataset && target.dataset.tri !== undefined ? Number(target.dataset.tri) : -1;
  if (idx !== hoveredTriIdx) {
    hoveredTriIdx = idx;
    render();
  }
});

svg.addEventListener("mouseleave", () => {
  statCursorEl.textContent = "—";
  if (hoveredTriIdx !== -1) {
    hoveredTriIdx = -1;
    render();
  }
});

[toggleVoronoi, toggleCircles, toggleGrid, toggleIds].forEach((el) => {
  el.addEventListener("change", render);
});

presetButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    activePreset = btn.dataset.preset;
    presetButtons.forEach((b) => b.classList.toggle("is-active", b === btn));
    pts = buildPreset(activePreset);
    hoveredTriIdx = -1;
    render();
  });
});

undoBtn.addEventListener("click", () => {
  if (pts.length > 3) {
    pts.pop();
    hoveredTriIdx = -1;
    render();
  }
});

resetBtn.addEventListener("click", () => {
  pts = buildPreset(activePreset);
  hoveredTriIdx = -1;
  render();
});

pts = buildPreset(activePreset);
render();
