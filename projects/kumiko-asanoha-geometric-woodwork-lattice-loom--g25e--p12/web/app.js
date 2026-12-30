(() => {
  const WOODS = {
    hinoki: { bg: "#1c1712", frame: "#ebd3b0", infill: "#d8b480" },
    sugi: { bg: "#1a1210", frame: "#d88c60", infill: "#b96a42" },
    walnut: { bg: "#141110", frame: "#a8876b", infill: "#7d5d44" },
  };

  const canvas = document.getElementById("kumiko-canvas");
  const ctx = canvas.getContext("2d");
  const patternSel = document.getElementById("pattern-sel");
  const woodSel = document.getElementById("wood-sel");
  const sideRange = document.getElementById("side-range");
  const kerfRange = document.getElementById("kerf-range");
  const bomBody = document.getElementById("bom-body");

  let currentStrips = [];

  function addTri(out, p0, p1, p2, pat) {
    out.push({ x1: p0[0], y1: p0[1], x2: p1[0], y2: p1[1], role: "frame", bevel: 60 });
    out.push({ x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1], role: "frame", bevel: 60 });
    out.push({ x1: p2[0], y1: p2[1], x2: p0[0], y2: p0[1], role: "frame", bevel: 60 });

    const cx = (p0[0] + p1[0] + p2[0]) / 3;
    const cy = (p0[1] + p1[1] + p2[1]) / 3;
    const m01 = [(p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2];
    const m12 = [(p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2];
    const m20 = [(p2[0] + p0[0]) / 2, (p2[1] + p0[1]) / 2];

    if (pat === "asanoha") {
      [p0, p1, p2].forEach((v) => out.push({ x1: cx, y1: cy, x2: v[0], y2: v[1], role: "spoke", bevel: 30 }));
      [m01, m12, m20].forEach((m) => out.push({ x1: cx, y1: cy, x2: m[0], y2: m[1], role: "hinge", bevel: 60 }));
    } else if (pat === "goma") {
      out.push({ x1: m01[0], y1: m01[1], x2: m12[0], y2: m12[1], role: "goma", bevel: 60 });
      out.push({ x1: m12[0], y1: m12[1], x2: m20[0], y2: m20[1], role: "goma", bevel: 60 });
      out.push({ x1: m20[0], y1: m20[1], x2: m01[0], y2: m01[1], role: "goma", bevel: 60 });
    } else {
      [m01, m12, m20].forEach((m) => out.push({ x1: cx, y1: cy, x2: m[0], y2: m[1], role: "petal", bevel: 60 }));
      [[p0, m01, m20], [p1, m01, m12], [p2, m12, m20]].forEach(([v, a, b]) => {
        out.push({
          x1: (v[0] + a[0]) / 2, y1: (v[1] + a[1]) / 2,
          x2: (v[0] + b[0]) / 2, y2: (v[1] + b[1]) / 2,
          role: "bridge", bevel: 60,
        });
      });
    }
  }

  function redraw() {
    const pat = patternSel.value;
    const wood = WOODS[woodSel.value];
    const side = Number(sideRange.value);
    const kerf = Number(kerfRange.value);
    document.getElementById("side-val").textContent = String(side);
    document.getElementById("kerf-val").textContent = kerf.toFixed(1);

    const h = (side * Math.sqrt(3)) / 2;
    const cols = Math.ceil(canvas.width / side) + 1;
    const rows = Math.ceil(canvas.height / h) + 1;
    const raw = [];
    for (let r = 0; r < rows; r++) {
      const y0 = r * h, y1 = (r + 1) * h;
      for (let c = -1; c < cols; c++) {
        const xb = c * side + (r % 2 === 1 ? 0.5 * side : 0);
        addTri(raw, [xb, y1], [xb + side, y1], [xb + 0.5 * side, y0], pat);
        addTri(raw, [xb + 0.5 * side, y0], [xb + 1.5 * side, y0], [xb + side, y1], pat);
      }
    }

    const seen = new Set();
    currentStrips = [];
    for (const s of raw) {
      const a = `${Math.round(s.x1)},${Math.round(s.y1)}`;
      const b = `${Math.round(s.x2)},${Math.round(s.y2)}`;
      const key = a < b ? `${a}|${b}` : `${b}|${a}`;
      if (!seen.has(key)) { seen.add(key); currentStrips.push(s); }
    }

    ctx.fillStyle = wood.bg;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.lineCap = "round";
    for (const s of currentStrips) {
      ctx.strokeStyle = s.role === "frame" ? wood.frame : wood.infill;
      ctx.lineWidth = s.role === "frame" ? kerf * 1.25 : kerf;
      ctx.beginPath();
      ctx.moveTo(s.x1, s.y1);
      ctx.lineTo(s.x2, s.y2);
      ctx.stroke();
    }

    const counts = new Map();
    for (const s of currentStrips) {
      const len = Math.hypot(s.x2 - s.x1, s.y2 - s.y1).toFixed(1);
      const k = `${s.role}|${len}|${s.bevel}`;
      counts.set(k, (counts.get(k) || 0) + 1);
    }
    bomBody.innerHTML = "";
    for (const [k, qty] of counts.entries()) {
      const [role, len, bevel] = k.split("|");
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${role}</td><td>${len}</td><td>${bevel}°</td><td>${qty}</td>`;
      bomBody.appendChild(tr);
    }
  }

  document.getElementById("btn-export").addEventListener("click", () => {
    const wood = WOODS[woodSel.value];
    const lines = [
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${canvas.width} ${canvas.height}">`,
      `<rect width="100%" height="100%" fill="${wood.bg}"/>`,
      ...currentStrips.map(
        (s) => `<line x1="${s.x1.toFixed(1)}" y1="${s.y1.toFixed(1)}" x2="${s.x2.toFixed(1)}" y2="${s.y2.toFixed(1)}" stroke="${s.role === "frame" ? wood.frame : wood.infill}" stroke-width="${s.role === "frame" ? (Number(kerfRange.value) * 1.25).toFixed(2) : kerfRange.value}" stroke-linecap="round"/>`
      ),
      "</svg>",
    ];
    const blob = new Blob([lines.join("\n")], { type: "image/svg+xml" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `kumiko-${patternSel.value}.svg`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });

  [patternSel, woodSel, sideRange, kerfRange].forEach((el) => el.addEventListener("input", redraw));
  redraw();
})();
