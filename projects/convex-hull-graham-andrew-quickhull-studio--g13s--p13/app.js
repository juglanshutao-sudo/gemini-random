(() => {
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const algoEl = document.getElementById("algo");
  const distEl = document.getElementById("dist");
  const genBtn = document.getElementById("gen");
  const clearBtn = document.getElementById("clear");
  const cursorCoord = document.getElementById("cursorCoord");
  const statPts = document.getElementById("statPts");
  const statHull = document.getElementById("statHull");
  const statOps = document.getElementById("statOps");
  const statDiam = document.getElementById("statDiam");
  const infoEl = document.getElementById("info");

  const PALETTE = {
    paper: "#FAF9F5",
    minorGrid: "#EDEAE0",
    majorGrid: "#DBD6C7",
    tickText: "#475569",
    ink: "#1E293B",
    hullStroke: "#1D4ED8",
    hullFill: "rgba(29, 78, 216, 0.09)",
    signal: "#DC2626",
  };

  let pts = [];

  function cross(o, a, b) {
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  }

  function d2(a, b) {
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2;
  }

  function dedup(points) {
    const s = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    return s.filter((p, i) => i === 0 || p[0] !== s[i - 1][0] || p[1] !== s[i - 1][1]);
  }

  function hullAndrew(points) {
    let ops = 0;
    const s = dedup(points);
    if (s.length <= 2) return { hull: s, ops, pivot: s[0] || null };
    const lo = [];
    const hi = [];
    for (const p of s) {
      while (lo.length >= 2 && (++ops, cross(lo[lo.length - 2], lo[lo.length - 1], p) <= 0)) {
        lo.pop();
      }
      lo.push(p);
    }
    for (let i = s.length - 1; i >= 0; i--) {
      const p = s[i];
      while (hi.length >= 2 && (++ops, cross(hi[hi.length - 2], hi[hi.length - 1], p) <= 0)) {
        hi.pop();
      }
      hi.push(p);
    }
    lo.pop();
    hi.pop();
    return { hull: lo.concat(hi), ops, pivot: s[0] };
  }

  function hullGraham(points) {
    let ops = 0;
    const s = dedup(points);
    if (s.length <= 2) return { hull: s, ops, pivot: s[0] || null };
    let piv = s[0];
    for (const p of s) {
      if (p[1] < piv[1] || (p[1] === piv[1] && p[0] < piv[0])) piv = p;
    }
    const rest = s
      .filter((p) => p !== piv)
      .sort(
        (a, b) =>
          Math.atan2(a[1] - piv[1], a[0] - piv[0]) - Math.atan2(b[1] - piv[1], b[0] - piv[0]) ||
          d2(piv, a) - d2(piv, b)
      );
    const h = [piv];
    for (const p of rest) {
      while (h.length >= 2 && (++ops, cross(h[h.length - 2], h[h.length - 1], p) <= 0)) {
        h.pop();
      }
      h.push(p);
    }
    return { hull: h, ops, pivot: piv };
  }

  function hullJarvis(points) {
    let ops = 0;
    const s = dedup(points);
    if (s.length <= 2) return { hull: s, ops, pivot: s[0] || null };
    const start = s[0];
    const h = [];
    let cur = start;
    do {
      h.push(cur);
      let nxt = s[0] === cur ? s[1] : s[0];
      for (const c of s) {
        if (c === cur || c === nxt) continue;
        ops++;
        const cr = cross(cur, nxt, c);
        if (cr < 0 || (cr === 0 && d2(cur, c) > d2(cur, nxt))) nxt = c;
      }
      cur = nxt;
    } while (cur !== start && h.length <= s.length);
    return { hull: h, ops, pivot: start };
  }

  function hullQuick(points) {
    let ops = 0;
    const s = dedup(points);
    if (s.length <= 2) return { hull: s, ops, pivot: s[0] || null };
    const L = s[0];
    const R = s[s.length - 1];
    function build(a, b, sub) {
      if (!sub.length) return [];
      let far = sub[0];
      let best = -1;
      for (const p of sub) {
        ops++;
        const v = Math.abs(cross(a, b, p));
        if (v > best) {
          best = v;
          far = p;
        }
      }
      return build(a, far, sub.filter((p) => (++ops, cross(a, far, p) < 0))).concat(
        [far],
        build(far, b, sub.filter((p) => (++ops, cross(far, b, p) < 0)))
      );
    }
    const hull = [L].concat(
      build(L, R, s.filter((p) => cross(L, R, p) < 0)),
      [R],
      build(R, L, s.filter((p) => cross(R, L, p) < 0))
    );
    return { hull, ops, pivot: L };
  }

  function calipersDiameter(h) {
    if (h.length < 2) return null;
    let best = -1;
    let pair = [h[0], h[1]];
    let j = 1;
    const n = h.length;
    for (let i = 0; i < n; i++) {
      const ni = (i + 1) % n;
      while (
        Math.abs(cross(h[i], h[ni], h[(j + 1) % n])) > Math.abs(cross(h[i], h[ni], h[j]))
      ) {
        j = (j + 1) % n;
      }
      for (const c of [h[i], h[ni]]) {
        const dist = d2(c, h[j]);
        if (dist > best) {
          best = dist;
          pair = [c, h[j]];
        }
      }
    }
    return { dist: Math.sqrt(best), pair };
  }

  function drawDraftingGrid() {
    ctx.fillStyle = PALETTE.paper;
    ctx.fillRect(0, 0, cv.width, cv.height);

    ctx.lineWidth = 1;
    ctx.strokeStyle = PALETTE.minorGrid;
    ctx.beginPath();
    for (let x = 20; x < cv.width; x += 20) {
      ctx.moveTo(x + 0.5, 0);
      ctx.lineTo(x + 0.5, cv.height);
    }
    for (let y = 20; y < cv.height; y += 20) {
      ctx.moveTo(0, y + 0.5);
      ctx.lineTo(cv.width, y + 0.5);
    }
    ctx.stroke();

    ctx.strokeStyle = PALETTE.majorGrid;
    ctx.beginPath();
    for (let x = 100; x < cv.width; x += 100) {
      ctx.moveTo(x + 0.5, 0);
      ctx.lineTo(x + 0.5, cv.height);
    }
    for (let y = 100; y < cv.height; y += 100) {
      ctx.moveTo(0, y + 0.5);
      ctx.lineTo(cv.width, y + 0.5);
    }
    ctx.stroke();

    ctx.fillStyle = PALETTE.tickText;
    ctx.font = "10px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
    for (let x = 100; x < cv.width; x += 100) {
      ctx.fillText(String(x), x + 4, 13);
    }
    for (let y = 100; y < cv.height; y += 100) {
      ctx.fillText(String(y), 5, y - 4);
    }
  }

  function render() {
    drawDraftingGrid();
    const mode = algoEl.value;
    const { hull, ops, pivot } =
      mode === "graham"
        ? hullGraham(pts)
        : mode === "jarvis"
          ? hullJarvis(pts)
          : mode === "quickhull"
            ? hullQuick(pts)
            : hullAndrew(pts);

    if (hull.length >= 2) {
      ctx.beginPath();
      ctx.moveTo(hull[0][0], hull[0][1]);
      for (let i = 1; i < hull.length; i++) ctx.lineTo(hull[i][0], hull[i][1]);
      ctx.closePath();
      ctx.fillStyle = PALETTE.hullFill;
      ctx.fill();
      ctx.strokeStyle = PALETTE.hullStroke;
      ctx.lineWidth = 2;
      ctx.stroke();
    }

    const diam = calipersDiameter(hull);
    if (diam) {
      ctx.save();
      ctx.setLineDash([6, 4]);
      ctx.strokeStyle = PALETTE.signal;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(diam.pair[0][0], diam.pair[0][1]);
      ctx.lineTo(diam.pair[1][0], diam.pair[1][1]);
      ctx.stroke();
      ctx.restore();
    }

    for (const p of pts) {
      ctx.beginPath();
      ctx.arc(p[0], p[1], 3, 0, Math.PI * 2);
      ctx.fillStyle = PALETTE.ink;
      ctx.fill();
    }

    for (const p of hull) {
      ctx.beginPath();
      ctx.arc(p[0], p[1], 5, 0, Math.PI * 2);
      ctx.fillStyle = PALETTE.paper;
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = PALETTE.hullStroke;
      ctx.stroke();
    }

    if (pivot) {
      ctx.beginPath();
      ctx.arc(pivot[0], pivot[1], 6, 0, Math.PI * 2);
      ctx.fillStyle = PALETTE.signal;
      ctx.fill();
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = PALETTE.paper;
      ctx.stroke();
    }

    const diamText = diam ? diam.dist.toFixed(1) : "0.0";
    statPts.textContent = String(pts.length);
    statHull.textContent = String(hull.length);
    statOps.textContent = String(ops);
    statDiam.textContent = diamText;
    infoEl.textContent = `Points: ${pts.length} | Hull: ${hull.length} | Orientation Ops: ${ops} | Calipers Diameter: ${diamText}`;
  }

  function generate() {
    const mode = distEl.value;
    pts = [];
    if (mode === "uniform") {
      for (let i = 0; i < 50; i++) {
        pts.push([80 + Math.random() * 520, 60 + Math.random() * 400]);
      }
    } else if (mode === "circle") {
      for (let i = 0; i < 40; i++) {
        const a = (i * Math.PI * 2) / 40;
        pts.push([340 + 190 * Math.cos(a), 260 + 190 * Math.sin(a)]);
      }
    } else {
      for (let x = 0; x < 6; x++) {
        for (let y = 0; y < 6; y++) {
          pts.push([140 + x * 80, 90 + y * 68]);
        }
      }
    }
    render();
  }

  function toCanvasCoords(event) {
    const rect = cv.getBoundingClientRect();
    const scaleX = cv.width / rect.width;
    const scaleY = cv.height / rect.height;
    return [
      Math.max(0, Math.min(cv.width, (event.clientX - rect.left) * scaleX)),
      Math.max(0, Math.min(cv.height, (event.clientY - rect.top) * scaleY)),
    ];
  }

  cv.addEventListener("click", (e) => {
    pts.push(toCanvasCoords(e));
    render();
  });

  cv.addEventListener("mousemove", (e) => {
    const [x, y] = toCanvasCoords(e);
    cursorCoord.textContent = `x: ${x.toFixed(0).padStart(3, " ")}, y: ${y.toFixed(0).padStart(3, " ")}`;
  });

  cv.addEventListener("mouseleave", () => {
    cursorCoord.textContent = "x: —, y: —";
  });

  algoEl.addEventListener("change", render);
  genBtn.addEventListener("click", generate);
  clearBtn.addEventListener("click", () => {
    pts = [];
    render();
  });

  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "SELECT" || e.target.tagName === "INPUT") return;
    if (e.key === "g" || e.key === "G") generate();
    else if (e.key === "c" || e.key === "C") {
      pts = [];
      render();
    }
  });

  generate();
})();
