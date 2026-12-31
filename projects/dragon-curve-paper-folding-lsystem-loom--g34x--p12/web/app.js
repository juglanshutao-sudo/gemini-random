(function () {
  const canvas = document.getElementById("canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const variantEl = document.getElementById("variant");
  const orderEl = document.getElementById("order");
  const angleEl = document.getElementById("angle");
  const metricsEl = document.getElementById("metrics");
  let morphing = false, morphT = 0;
  let lastRender = { curves: [], ox: 0, oy: 0, scale: 1 };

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
    const rad = deg * Math.PI / 180;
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
      return [pts];
    }
    if (variant === "terdragon") {
      let seq = "F";
      const lim = Math.min(order, 8);
      for (let i = 0; i < lim; i++) seq = seq.replace(/F/g, "F+F-F");
      let x = 0, y = 0, h = 0;
      const ang = (120 * deg / 90) * Math.PI / 180;
      const pts = [[0, 0]];
      for (const ch of seq) {
        if (ch === "+") h += ang;
        else if (ch === "-") h -= ang;
        else { x += Math.cos(h); y += Math.sin(h); pts.push([x, y]); }
      }
      return [pts];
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
    if (variant === "twindragon") return [trace(0), trace(Math.PI)];
    return [trace(0)];
  }

  function render() {
    const variant = variantEl.value;
    const order = parseInt(orderEl.value, 10);
    const deg = parseFloat(angleEl.value);
    document.getElementById("valOrder").textContent = order;
    document.getElementById("valAngle").textContent = deg.toFixed(0);

    const curves = buildPoints(variant, order, deg);
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const c of curves) for (const [x, y] of c) {
      if (x < minX) minX = x; if (x > maxX) maxX = x;
      if (y < minY) minY = y; if (y > maxY) maxY = y;
    }
    const span = Math.max(maxX - minX, maxY - minY, 1e-6);
    const pad = 36;
    const scale = Math.min(canvas.width - 2 * pad, canvas.height - 2 * pad) / span;
    const ox = (canvas.width - (maxX - minX) * scale) / 2 - minX * scale;
    const oy = (canvas.height - (maxY - minY) * scale) / 2 - minY * scale;
    lastRender = { curves, ox, oy, scale };

    ctx.fillStyle = "#070a0e";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    curves.forEach((pts, ci) => {
      for (let i = 1; i < pts.length; i++) {
        const hue = (ci * 140 + (i / pts.length) * 200) % 360;
        ctx.strokeStyle = `hsl(${hue}, 82%, 62%)`;
        ctx.lineWidth = order > 12 ? 1.0 : 1.5;
        ctx.beginPath();
        ctx.moveTo(ox + pts[i - 1][0] * scale, oy + pts[i - 1][1] * scale);
        ctx.lineTo(ox + pts[i][0] * scale, oy + pts[i][1] * scale);
        ctx.stroke();
      }
    });

    const totalSegs = curves.reduce((acc, c) => acc + c.length - 1, 0);
    metricsEl.textContent = `Segments: ${totalSegs.toLocaleString()} | Angle: ${deg.toFixed(0)} deg | Curves: ${curves.length}`;
    if (morphing) {
      morphT += 0.03;
      angleEl.value = String(Math.round(90 + 35 * Math.sin(morphT)));
      requestAnimationFrame(render);
    }
  }

  variantEl.onchange = render;
  orderEl.oninput = render;
  angleEl.oninput = render;
  document.getElementById("morphBtn").onclick = () => {
    morphing = !morphing;
    document.getElementById("morphBtn").textContent = morphing ? "Stop Morph" : "Animate Fold";
    if (morphing) render();
  };
  document.getElementById("exportBtn").onclick = () => {
    const { curves, ox, oy, scale } = lastRender;
    const polylines = curves.map((pts, ci) => {
      const pstr = pts.map(([x, y]) => `${(ox + x * scale).toFixed(1)},${(oy + y * scale).toFixed(1)}`).join(" ");
      const stroke = ci === 0 ? "#38bdf8" : "#f472b6";
      return `<polyline fill="none" stroke="${stroke}" stroke-width="1.2" points="${pstr}"/>`;
    }).join("");
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${canvas.width}" height="${canvas.height}" style="background:#070a0e">${polylines}</svg>`;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
    a.download = `dragon-${variantEl.value}-order-${orderEl.value}.svg`;
    a.click();
  };
  render();
})();
