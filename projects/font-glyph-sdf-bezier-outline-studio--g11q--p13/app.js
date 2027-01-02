import { computeGlyphSDF, flattenContour } from "./src/glyph_sdf.js";

const GLYPH_PRESETS = {
  O: [
    [
      { type: "quad", p0: { x: 0.5, y: 0.1 }, p1: { x: 0.9, y: 0.1 }, p2: { x: 0.9, y: 0.5 } },
      { type: "quad", p0: { x: 0.9, y: 0.5 }, p1: { x: 0.9, y: 0.9 }, p2: { x: 0.5, y: 0.9 } },
      { type: "quad", p0: { x: 0.5, y: 0.9 }, p1: { x: 0.1, y: 0.9 }, p2: { x: 0.1, y: 0.5 } },
      { type: "quad", p0: { x: 0.1, y: 0.5 }, p1: { x: 0.1, y: 0.1 }, p2: { x: 0.5, y: 0.1 } }
    ],
    [
      { type: "quad", p0: { x: 0.5, y: 0.28 }, p1: { x: 0.72, y: 0.28 }, p2: { x: 0.72, y: 0.5 } },
      { type: "quad", p0: { x: 0.72, y: 0.5 }, p1: { x: 0.72, y: 0.72 }, p2: { x: 0.5, y: 0.72 } },
      { type: "quad", p0: { x: 0.5, y: 0.72 }, p1: { x: 0.28, y: 0.72 }, p2: { x: 0.28, y: 0.5 } },
      { type: "quad", p0: { x: 0.28, y: 0.5 }, p1: { x: 0.28, y: 0.28 }, p2: { x: 0.5, y: 0.28 } }
    ]
  ],
  S: [
    [
      { type: "cubic", p0: { x: 0.72, y: 0.22 }, p1: { x: 0.65, y: 0.08 }, p2: { x: 0.25, y: 0.1 }, p3: { x: 0.25, y: 0.3 } },
      { type: "cubic", p0: { x: 0.25, y: 0.3 }, p1: { x: 0.25, y: 0.52 }, p2: { x: 0.62, y: 0.44 }, p3: { x: 0.62, y: 0.66 } },
      { type: "cubic", p0: { x: 0.62, y: 0.66 }, p1: { x: 0.62, y: 0.79 }, p2: { x: 0.36, y: 0.79 }, p3: { x: 0.26, y: 0.68 } },
      { type: "line", p0: { x: 0.26, y: 0.68 }, p1: { x: 0.18, y: 0.77 } },
      { type: "cubic", p0: { x: 0.18, y: 0.77 }, p1: { x: 0.34, y: 0.94 }, p2: { x: 0.78, y: 0.92 }, p3: { x: 0.78, y: 0.66 } },
      { type: "cubic", p0: { x: 0.78, y: 0.66 }, p1: { x: 0.78, y: 0.4 }, p2: { x: 0.41, y: 0.44 }, p3: { x: 0.41, y: 0.29 } },
      { type: "cubic", p0: { x: 0.41, y: 0.29 }, p1: { x: 0.41, y: 0.18 }, p2: { x: 0.61, y: 0.2 }, p3: { x: 0.66, y: 0.3 } },
      { type: "line", p0: { x: 0.66, y: 0.3 }, p1: { x: 0.72, y: 0.22 } }
    ]
  ],
  A: [
    [
      { type: "line", p0: { x: 0.5, y: 0.1 }, p1: { x: 0.88, y: 0.88 } },
      { type: "line", p0: { x: 0.88, y: 0.88 }, p1: { x: 0.71, y: 0.88 } },
      { type: "line", p0: { x: 0.71, y: 0.88 }, p1: { x: 0.63, y: 0.7 } },
      { type: "line", p0: { x: 0.63, y: 0.7 }, p1: { x: 0.37, y: 0.7 } },
      { type: "line", p0: { x: 0.37, y: 0.7 }, p1: { x: 0.29, y: 0.88 } },
      { type: "line", p0: { x: 0.29, y: 0.88 }, p1: { x: 0.12, y: 0.88 } },
      { type: "line", p0: { x: 0.12, y: 0.88 }, p1: { x: 0.5, y: 0.1 } }
    ],
    [
      { type: "line", p0: { x: 0.5, y: 0.31 }, p1: { x: 0.58, y: 0.56 } },
      { type: "line", p0: { x: 0.58, y: 0.56 }, p1: { x: 0.42, y: 0.56 } },
      { type: "line", p0: { x: 0.42, y: 0.56 }, p1: { x: 0.5, y: 0.31 } }
    ]
  ],
  Q: [
    [
      { type: "quad", p0: { x: 0.48, y: 0.1 }, p1: { x: 0.86, y: 0.1 }, p2: { x: 0.86, y: 0.48 } },
      { type: "quad", p0: { x: 0.86, y: 0.48 }, p1: { x: 0.86, y: 0.74 }, p2: { x: 0.69, y: 0.82 } },
      { type: "line", p0: { x: 0.69, y: 0.82 }, p1: { x: 0.86, y: 0.94 } },
      { type: "line", p0: { x: 0.86, y: 0.94 }, p1: { x: 0.73, y: 0.94 } },
      { type: "line", p0: { x: 0.73, y: 0.94 }, p1: { x: 0.57, y: 0.85 } },
      { type: "quad", p0: { x: 0.57, y: 0.85 }, p1: { x: 0.1, y: 0.89 }, p2: { x: 0.1, y: 0.48 } },
      { type: "quad", p0: { x: 0.1, y: 0.48 }, p1: { x: 0.1, y: 0.1 }, p2: { x: 0.48, y: 0.1 } }
    ],
    [
      { type: "quad", p0: { x: 0.48, y: 0.27 }, p1: { x: 0.69, y: 0.27 }, p2: { x: 0.69, y: 0.48 } },
      { type: "quad", p0: { x: 0.69, y: 0.48 }, p1: { x: 0.69, y: 0.69 }, p2: { x: 0.48, y: 0.69 } },
      { type: "quad", p0: { x: 0.48, y: 0.69 }, p1: { x: 0.27, y: 0.69 }, p2: { x: 0.27, y: 0.48 } },
      { type: "quad", p0: { x: 0.27, y: 0.48 }, p1: { x: 0.27, y: 0.27 }, p2: { x: 0.48, y: 0.27 } }
    ]
  ]
};

function cloneContours(contours) {
  return contours.map((c) =>
    c.map((seg) => {
      const copy = { type: seg.type };
      ["p0", "p1", "p2", "p3"].forEach((k) => {
        if (seg[k]) copy[k] = { x: seg[k].x, y: seg[k].y };
      });
      return copy;
    })
  );
}

const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");

const metaGlyph = document.getElementById("metaGlyph");
const metaGrid = document.getElementById("metaGrid");
const cursorReadout = document.getElementById("cursorReadout");
const statContours = document.getElementById("statContours");
const statSegments = document.getElementById("statSegments");
const statMin = document.getElementById("statMin");
const statMax = document.getElementById("statMax");

const chkHandles = document.getElementById("chkHandles");
const chkGuides = document.getElementById("chkGuides");
const chkOutline = document.getElementById("chkOutline");
const resSelect = document.getElementById("resSelect");
const stepsSlider = document.getElementById("stepsSlider");
const bandSlider = document.getElementById("bandSlider");
const spreadSlider = document.getElementById("spreadSlider");
const stepsVal = document.getElementById("stepsVal");
const bandVal = document.getElementById("bandVal");
const spreadVal = document.getElementById("spreadVal");
const btnReset = document.getElementById("btnReset");
const btnExport = document.getElementById("btnExport");

const glyphBtns = Array.from(document.querySelectorAll(".glyph-btn"));
const segBtns = Array.from(document.querySelectorAll(".seg-btn"));

const offscreen = document.createElement("canvas");
const offCtx = offscreen.getContext("2d");

let activeGlyphKey = "O";
let contours = cloneContours(GLYPH_PRESETS.O);
let mode = "contours";
let sdfRes = parseInt(resSelect.value, 10);
let stepsPerCurve = parseInt(stepsSlider.value, 10);
let bandFreq = parseInt(bandSlider.value, 10);
let threshold = parseFloat(spreadSlider.value);

let currentSDF = null;
let dragTarget = null;
let hoverTarget = null;

function recomputeSDF() {
  currentSDF = computeGlyphSDF(contours, sdfRes, sdfRes, stepsPerCurve);
  let minD = Infinity;
  let maxD = -Infinity;
  for (let i = 0; i < currentSDF.length; i++) {
    const v = currentSDF[i];
    if (v < minD) minD = v;
    if (v > maxD) maxD = v;
  }
  const segCount = contours.reduce((acc, c) => acc + c.length, 0);
  statContours.textContent = String(contours.length);
  statSegments.textContent = String(segCount);
  statMin.textContent = minD.toFixed(3);
  statMax.textContent = maxD.toFixed(3);
  metaGrid.textContent = `${sdfRes} × ${sdfRes}`;
  metaGlyph.textContent = `GLYPH ${activeGlyphKey}`;
}

function drawSDFBackground() {
  if (!currentSDF) return;
  offscreen.width = sdfRes;
  offscreen.height = sdfRes;
  const img = offCtx.createImageData(sdfRes, sdfRes);
  const data = img.data;

  for (let i = 0; i < currentSDF.length; i++) {
    const d = currentSDF[i] - threshold;
    const p = i * 4;
    let r = 251;
    let g = 251;
    let b = 249;

    if (mode === "field") {
      if (d < 0) {
        const t = Math.min(1, Math.abs(d) * 5.2);
        r = 251 - t * (251 - 37);
        g = 251 - t * (251 - 99);
        b = 249 - t * (249 - 235);
      } else {
        const t = Math.min(1, d * 4.5);
        r = 251 - t * 65;
        g = 251 - t * 63;
        b = 249 - t * 58;
      }
    } else if (mode === "threshold") {
      const edge = 1 / sdfRes;
      const alpha = Math.max(0, Math.min(1, 0.5 - d / edge));
      r = Math.round(251 * (1 - alpha) + 17 * alpha);
      g = Math.round(251 * (1 - alpha) + 19 * alpha);
      b = Math.round(249 * (1 - alpha) + 21 * alpha);
    } else {
      // Swiss specimen cobalt iso-contours
      const wave = Math.abs(Math.sin(d * bandFreq * Math.PI));
      const isLine = wave < 0.14;
      const inside = d < 0;
      if (inside) {
        r = isLine ? 37 : 226;
        g = isLine ? 99 : 235;
        b = isLine ? 235 : 252;
      } else {
        const fade = Math.max(0, 1 - d * 2.4);
        if (isLine && fade > 0.08) {
          r = Math.round(251 - fade * (251 - 37));
          g = Math.round(251 - fade * (251 - 99));
          b = Math.round(249 - fade * (249 - 235));
        } else {
          r = 251;
          g = 251;
          b = 249;
        }
      }
    }

    data[p] = r;
    data[p + 1] = g;
    data[p + 2] = b;
    data[p + 3] = 255;
  }

  offCtx.putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = mode !== "field";
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(offscreen, 0, 0, canvas.width, canvas.height);
}

function drawMetricGuides() {
  const W = canvas.width;
  const H = canvas.height;
  const guides = [
    { y: 0.1, label: "CAP 0.10", dash: [4, 4] },
    { y: 0.28, label: "x-HEIGHT 0.28", dash: [3, 5] },
    { y: 0.5, label: "CENTER 0.50", dash: [2, 6] },
    { y: 0.72, label: "COUNTER 0.72", dash: [3, 5] },
    { y: 0.88, label: "BASELINE 0.88", dash: [] }
  ];

  ctx.save();
  ctx.font = '11px ui-monospace, "SFMono-Regular", Menlo, monospace';
  ctx.textBaseline = "bottom";

  for (const g of guides) {
    const py = Math.round(g.y * H) + 0.5;
    ctx.setLineDash(g.dash);
    ctx.strokeStyle = g.label.startsWith("BASELINE")
      ? "rgba(17, 19, 21, 0.55)"
      : "rgba(17, 19, 21, 0.2)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, py);
    ctx.lineTo(W, py);
    ctx.stroke();

    ctx.setLineDash([]);
    ctx.fillStyle = "#525860";
    ctx.fillText(g.label, 8, py - 3);
  }
  ctx.restore();
}

function drawVectorOutline() {
  const W = canvas.width;
  const H = canvas.height;
  ctx.save();
  ctx.strokeStyle = "#111315";
  ctx.lineWidth = 2.2;
  for (const contour of contours) {
    const pts = flattenContour(contour, stepsPerCurve);
    ctx.beginPath();
    pts.forEach((pt, idx) => {
      const px = pt.x * W;
      const py = pt.y * H;
      if (idx === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.closePath();
    ctx.stroke();
  }
  ctx.restore();
}

function drawHandles() {
  const W = canvas.width;
  const H = canvas.height;
  ctx.save();

  for (let ci = 0; ci < contours.length; ci++) {
    const contour = contours[ci];
    for (let si = 0; si < contour.length; si++) {
      const seg = contour[si];

      // Tangent arm lines
      ctx.strokeStyle = "rgba(192, 38, 211, 0.65)";
      ctx.lineWidth = 1.25;
      ctx.beginPath();
      if (seg.type === "quad") {
        ctx.moveTo(seg.p0.x * W, seg.p0.y * H);
        ctx.lineTo(seg.p1.x * W, seg.p1.y * H);
        ctx.lineTo(seg.p2.x * W, seg.p2.y * H);
      } else if (seg.type === "cubic") {
        ctx.moveTo(seg.p0.x * W, seg.p0.y * H);
        ctx.lineTo(seg.p1.x * W, seg.p1.y * H);
        ctx.moveTo(seg.p3.x * W, seg.p3.y * H);
        ctx.lineTo(seg.p2.x * W, seg.p2.y * H);
      }
      ctx.stroke();

      // Off-curve control handles (magenta circles)
      const offKeys = seg.type === "quad" ? ["p1"] : seg.type === "cubic" ? ["p1", "p2"] : [];
      for (const k of offKeys) {
        const pt = seg[k];
        const isActive =
          (dragTarget && dragTarget.ci === ci && dragTarget.si === si && dragTarget.k === k) ||
          (hoverTarget && hoverTarget.ci === ci && hoverTarget.si === si && hoverTarget.k === k);
        ctx.fillStyle = "#C026D3";
        ctx.strokeStyle = "#FFFFFF";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(pt.x * W, pt.y * H, isActive ? 6.5 : 4.8, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }

      // On-curve anchor points (foundry jet squares)
      const endKey = seg.type === "cubic" ? "p3" : seg.type === "quad" ? "p2" : "p1";
      for (const k of ["p0", endKey]) {
        const pt = seg[k];
        const isActive =
          (dragTarget && dragTarget.ci === ci && dragTarget.si === si && dragTarget.k === k) ||
          (hoverTarget && hoverTarget.ci === ci && hoverTarget.si === si && hoverTarget.k === k);
        const s = isActive ? 9 : 7;
        ctx.fillStyle = "#FFFFFF";
        ctx.strokeStyle = "#111315";
        ctx.lineWidth = 1.8;
        ctx.fillRect(pt.x * W - s / 2, pt.y * H - s / 2, s, s);
        ctx.strokeRect(pt.x * W - s / 2, pt.y * H - s / 2, s, s);
      }
    }
  }
  ctx.restore();
}

function render() {
  drawSDFBackground();
  if (chkGuides.checked) drawMetricGuides();
  if (chkOutline.checked) drawVectorOutline();
  if (chkHandles.checked) drawHandles();
}

function pointerNorm(e) {
  const rect = canvas.getBoundingClientRect();
  return {
    x: Math.max(0.02, Math.min(0.98, (e.clientX - rect.left) / Math.max(1, rect.width))),
    y: Math.max(0.02, Math.min(0.98, (e.clientY - rect.top) / Math.max(1, rect.height)))
  };
}

function findNearestControl(nx, ny, maxDist = 0.035) {
  let best = null;
  let bestDist = maxDist;
  for (let ci = 0; ci < contours.length; ci++) {
    const contour = contours[ci];
    for (let si = 0; si < contour.length; si++) {
      const seg = contour[si];
      ["p0", "p1", "p2", "p3"].forEach((k) => {
        if (!seg[k]) return;
        const d = Math.hypot(seg[k].x - nx, seg[k].y - ny);
        if (d < bestDist) {
          bestDist = d;
          best = { ci, si, k, x: seg[k].x, y: seg[k].y };
        }
      });
    }
  }
  return best;
}

function moveJoinedAnchor(oldX, oldY, newX, newY) {
  for (const contour of contours) {
    for (const seg of contour) {
      ["p0", "p1", "p2", "p3"].forEach((k) => {
        if (!seg[k]) return;
        if (Math.hypot(seg[k].x - oldX, seg[k].y - oldY) < 0.001) {
          seg[k].x = newX;
          seg[k].y = newY;
        }
      });
    }
  }
}

function updateCursorReadout(nx, ny) {
  if (!currentSDF) return;
  const gx = Math.max(0, Math.min(sdfRes - 1, Math.floor(nx * sdfRes)));
  const gy = Math.max(0, Math.min(sdfRes - 1, Math.floor(ny * sdfRes)));
  const d = currentSDF[gy * sdfRes + gx];
  cursorReadout.textContent = `x: ${nx.toFixed(2)}  y: ${ny.toFixed(2)}  d: ${d >= 0 ? "+" : ""}${d.toFixed(3)}`;
}

canvas.addEventListener("pointerdown", (e) => {
  if (!chkHandles.checked) return;
  const { x, y } = pointerNorm(e);
  const hit = findNearestControl(x, y);
  if (hit) {
    dragTarget = hit;
    canvas.setPointerCapture(e.pointerId);
    render();
  }
});

canvas.addEventListener("pointermove", (e) => {
  const { x, y } = pointerNorm(e);
  updateCursorReadout(x, y);
  if (dragTarget) {
    const seg = contours[dragTarget.ci][dragTarget.si];
    const oldX = seg[dragTarget.k].x;
    const oldY = seg[dragTarget.k].y;
    const isEnd =
      dragTarget.k === "p0" ||
      (seg.type === "line" && dragTarget.k === "p1") ||
      (seg.type === "quad" && dragTarget.k === "p2") ||
      (seg.type === "cubic" && dragTarget.k === "p3");

    if (isEnd) {
      moveJoinedAnchor(oldX, oldY, x, y);
    } else {
      seg[dragTarget.k].x = x;
      seg[dragTarget.k].y = y;
    }
    recomputeSDF();
    render();
  } else if (chkHandles.checked) {
    const prev = hoverTarget;
    hoverTarget = findNearestControl(x, y);
    canvas.style.cursor = hoverTarget ? "grab" : "crosshair";
    const changed =
      (prev && !hoverTarget) ||
      (!prev && hoverTarget) ||
      (prev && hoverTarget && (prev.ci !== hoverTarget.ci || prev.si !== hoverTarget.si || prev.k !== hoverTarget.k));
    if (changed) render();
  }
});

function releaseDrag() {
  if (dragTarget) {
    dragTarget = null;
    canvas.style.cursor = "crosshair";
    render();
  }
}

canvas.addEventListener("pointerup", releaseDrag);
canvas.addEventListener("pointercancel", releaseDrag);
canvas.addEventListener("pointerleave", () => {
  releaseDrag();
  hoverTarget = null;
  cursorReadout.textContent = "x: —  y: —  d: —";
});

glyphBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    activeGlyphKey = btn.dataset.glyph;
    contours = cloneContours(GLYPH_PRESETS[activeGlyphKey]);
    glyphBtns.forEach((b) => {
      const active = b === btn;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    recomputeSDF();
    render();
  });
});

segBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    mode = btn.dataset.mode;
    segBtns.forEach((b) => {
      const active = b === btn;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    render();
  });
});

[chkHandles, chkGuides, chkOutline].forEach((el) => el.addEventListener("change", render));

resSelect.addEventListener("change", () => {
  sdfRes = parseInt(resSelect.value, 10);
  recomputeSDF();
  render();
});

stepsSlider.addEventListener("input", () => {
  stepsPerCurve = parseInt(stepsSlider.value, 10);
  stepsVal.textContent = String(stepsPerCurve);
  recomputeSDF();
  render();
});

bandSlider.addEventListener("input", () => {
  bandFreq = parseInt(bandSlider.value, 10);
  bandVal.textContent = String(bandFreq);
  render();
});

spreadSlider.addEventListener("input", () => {
  threshold = parseFloat(spreadSlider.value);
  spreadVal.textContent = threshold.toFixed(2);
  render();
});

btnReset.addEventListener("click", () => {
  contours = cloneContours(GLYPH_PRESETS[activeGlyphKey]);
  threshold = 0;
  spreadSlider.value = "0";
  spreadVal.textContent = "0.00";
  recomputeSDF();
  render();
});

btnExport.addEventListener("click", () => {
  canvas.toBlob((blob) => {
    if (!blob) return;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `glyph-sdf-${activeGlyphKey.toLowerCase()}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }, "image/png");
});

recomputeSDF();
render();
