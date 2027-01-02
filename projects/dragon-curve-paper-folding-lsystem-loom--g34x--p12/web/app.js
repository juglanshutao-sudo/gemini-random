(function () {
  const canvas = document.getElementById("canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const variantEl = document.getElementById("variant");
  const orderEl = document.getElementById("order");
  const angleEl = document.getElementById("angle");
  const metricsEl = document.getElementById("metrics");
  const creaseSummaryEl = document.getElementById("creaseSummary");
  let morphing = false, morphT = 0;
  let lastRender = { curves: [], ox: 0, oy: 0, scale: 1 };

  const PALETTE = {
    paper: "#F7F3EB",
    marginGuide: "rgba(31, 41, 55, 0.16)",
    crimson: [185, 28, 28],   // #B91C1C
    indigo: [29, 78, 216],    // #1D4ED8
    charcoal: "#1F2937",
  };

  function foldTurns(order) {
    let turns = [];
    for (let i = 0; i < order; i++) {
      const next = turns.slice();
      next.push(1);
      for (let j = turns.length - 1; j >= 0; j--) next.push(-turns[j]);
      turns = next;
    }
    return turns;
  }

  function buildPoints(variant, order, deg) {
    const rad = (deg * Math.PI) / 180;
    if (variant === "levy_c") {
      let seq = "F";
      const lim = Math.min(order, 12);
      for (let i = 0; i < lim; i++) seq = seq.replace(/F/g, "+F--F+");
      let x = 0, y = 0, h = 0;
      const pts = [[0, 0]];
      for (const ch of seq) {
        if (ch === "+") h += rad * 0.5;
        else if (ch === "-") h -= rad * 0.5;
        else { x += Math.cos(h); y += Math.sin(h); pts.push([x, y]); }
      }
      return { curves: [pts], turns: null };
    }
    if (variant === "terdragon") {
      let seq = "F";
      const lim = Math.min(order, 8);
      for (let i = 0; i < lim; i++) seq = seq.replace(/F/g, "F+F-F");
      let x = 0, y = 0, h = 0;
      const ang = ((120 * deg) / 90) * (Math.PI / 180);
      const pts = [[0, 0]];
      for (const ch of seq) {
        if (ch === "+") h += ang;
        else if (ch === "-") h -= ang;
        else { x += Math.cos(h); y += Math.sin(h); pts.push([x, y]); }
      }
      return { curves: [pts], turns: null };
    }
    const turns = foldTurns(order);
    function trace(startAngle) {
      let x = 0, y = 0, h = startAngle;
      const pts = [[0, 0]];
      for (const t of turns) {
        x += Math.cos(h); y += Math.sin(h); pts.push([x, y]);
        h += t * rad;
      }
      x += Math.cos(h); y += Math.sin(h); pts.push([x, y]);
      return pts;
    }
    if (variant === "twindragon") return { curves: [trace(0), trace(Math.PI)], turns };
    return { curves: [trace(0)], turns };
  }

  function lerpColor(a, b, t) {
    const r = Math.round(a[0] + (b[0] - a[0]) * t);
    const g = Math.round(a[1] + (b[1] - a[1]) * t);
    const bl = Math.round(a[2] + (b[2] - a[2]) * t);
    return `rgb(${r}, ${g}, ${bl})`;
  }

  function drawCornerMarks() {
    const m = 18;
    const len = 14;
    const w = canvas.width;
    const h = canvas.height;
    ctx.save();
    ctx.strokeStyle = PALETTE.marginGuide;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(m, m + len); ctx.lineTo(m, m); ctx.lineTo(m + len, m);
    ctx.moveTo(w - m - len, m); ctx.lineTo(w - m, m); ctx.lineTo(w - m, m + len);
    ctx.moveTo(m, h - m - len); ctx.lineTo(m, h - m); ctx.lineTo(m + len, h - m);
    ctx.moveTo(w - m - len, h - m); ctx.lineTo(w - m, h - m); ctx.lineTo(w - m, h - m - len);
    ctx.stroke();
    ctx.restore();
  }

  function render() {
    const variant = variantEl.value;
    const order = parseInt(orderEl.value, 10);
    const deg = parseFloat(angleEl.value);
    document.getElementById("valOrder").textContent = order;
    document.getElementById("valAngle").textContent = deg.toFixed(0);

    const { curves, turns } = buildPoints(variant, order, deg);
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const c of curves) for (const [x, y] of c) {
      if (x < minX) minX = x; if (x > maxX) maxX = x;
      if (y < minY) minY = y; if (y > maxY) maxY = y;
    }
    const span = Math.max(maxX - minX, maxY - minY, 1e-6);
    const pad = 48;
    const scale = Math.min(canvas.width - 2 * pad, canvas.height - 2 * pad) / span;
    const ox = (canvas.width - (maxX - minX) * scale) / 2 - minX * scale;
    const oy = (canvas.height - (maxY - minY) * scale) / 2 - minY * scale;
    lastRender = { curves, ox, oy, scale };

    ctx.fillStyle = PALETTE.paper;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    drawCornerMarks();

    curves.forEach((pts, ci) => {
      const lw = order > 12 ? 1.1 : 1.75;
      ctx.lineWidth = lw;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";

      if (curves.length === 2) {
        ctx.strokeStyle = ci === 0 ? "#B91C1C" : "#1D4ED8";
        ctx.beginPath();
        for (let i = 0; i < pts.length; i++) {
          const sx = ox + pts[i][0] * scale;
          const sy = oy + pts[i][1] * scale;
          if (i === 0) ctx.moveTo(sx, sy);
          else ctx.lineTo(sx, sy);
        }
        ctx.stroke();
      } else {
        const total = Math.max(1, pts.length - 1);
        for (let i = 1; i < pts.length; i++) {
          ctx.strokeStyle = lerpColor(PALETTE.crimson, PALETTE.indigo, (i - 1) / total);
          ctx.beginPath();
          ctx.moveTo(ox + pts[i - 1][0] * scale, oy + pts[i - 1][1] * scale);
          ctx.lineTo(ox + pts[i][0] * scale, oy + pts[i][1] * scale);
          ctx.stroke();
        }
      }
    });

    const totalSegs = curves.reduce((acc, c) => acc + c.length - 1, 0);
    metricsEl.textContent = `Segments: ${totalSegs.toLocaleString()} | Angle: ${deg.toFixed(0)} deg | Curves: ${curves.length}`;

    if (creaseSummaryEl) {
      if (turns) {
        const right = turns.filter((t) => t > 0).length;
        const left = turns.length - right;
        creaseSummaryEl.textContent = `Creases: ${turns.length.toLocaleString()} total (${right.toLocaleString()} R / ${left.toLocaleString()} L)`;
      } else if (variant === "levy_c") {
        creaseSummaryEl.textContent = "Rule: F -> +F--F+ (capped at order 12)";
      } else {
        creaseSummaryEl.textContent = "Rule: F -> F+F-F (capped at order 8)";
      }
    }

  }

  let morphRafId = null;

  function stepMorph() {
    if (!morphing) {
      morphRafId = null;
      return;
    }
    morphT += 0.03;
    angleEl.value = String(Math.round(90 + 35 * Math.sin(morphT)));
    render();
    morphRafId = requestAnimationFrame(stepMorph);
  }

  variantEl.onchange = render;
  orderEl.oninput = render;
  angleEl.oninput = render;
  document.getElementById("morphBtn").onclick = () => {
    morphing = !morphing;
    document.getElementById("morphBtn").textContent = morphing ? "Stop Morph" : "Animate Fold";
    if (morphRafId !== null) {
      cancelAnimationFrame(morphRafId);
      morphRafId = null;
    }
    if (morphing) {
      morphRafId = requestAnimationFrame(stepMorph);
    }
  };
  document.getElementById("exportBtn").onclick = () => {
    const { curves, ox, oy, scale } = lastRender;
    const polylines = curves.map((pts, ci) => {
      const pstr = pts.map(([x, y]) => `${(ox + x * scale).toFixed(1)},${(oy + y * scale).toFixed(1)}`).join(" ");
      const stroke = ci === 0 ? "#B91C1C" : "#1D4ED8";
      return `<polyline fill="none" stroke="${stroke}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round" points="${pstr}"/>`;
    }).join("");
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${canvas.width}" height="${canvas.height}" style="background:#F7F3EB">${polylines}</svg>`;
    const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `dragon-${variantEl.value}-order-${orderEl.value}.svg`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  render();
})();
