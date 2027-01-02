(() => {
  const G = 9.80665;
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const rdx = document.getElementById("rdx");
  const rdy = document.getElementById("rdy");
  const vdx = document.getElementById("vdx");
  const vdy = document.getElementById("vdy");
  const stats = document.getElementById("stats");
  const plateMeta = document.getElementById("plateMeta");
  const resetBtn = document.getElementById("resetBtn");
  let animId = null;

  const PLATE = {
    paper: "#F4EFE4",
    grid: "#DDD3BE",
    ink: "#1F2421",
    muted: "#514C42",
    verdigris: "#2A7B6F",
    brass: "#8E6A1E",
    copper: "#B85D19",
  };

  function solveCycloid(dx, dy) {
    let lo = 1e-6;
    let hi = 2 * Math.PI - 1e-6;
    const target = dx / dy;
    for (let i = 0; i < 80; i++) {
      const m = 0.5 * (lo + hi);
      if ((m - Math.sin(m)) / (1 - Math.cos(m)) < target) lo = m;
      else hi = m;
    }
    const thetaEnd = 0.5 * (lo + hi);
    return { R: dy / (1 - Math.cos(thetaEnd)), thetaEnd };
  }

  function buildTracks(dx, dy) {
    const { R, thetaEnd } = solveCycloid(dx, dy);
    const N = 200;
    const cyc = [];
    const para = [];
    const line = [];
    for (let i = 0; i <= N; i++) {
      const u = i / N;
      const th = u * thetaEnd;
      cyc.push([R * (th - Math.sin(th)), R * (1 - Math.cos(th))]);
      para.push([dx * u, dy * (2 * u - u * u)]);
      line.push([dx * u, dy * u]);
    }
    const cumTime = (pts) => {
      const ts = [0];
      for (let i = 0; i < pts.length - 1; i++) {
        const ds = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
        const v0 = Math.sqrt(Math.max(0, 2 * G * pts[i][1]));
        const v1 = Math.sqrt(Math.max(0, 2 * G * pts[i + 1][1]));
        ts.push(ts[ts.length - 1] + (2 * ds) / Math.max(1e-9, v0 + v1));
      }
      return ts;
    };
    return [
      { name: "Cycloid", color: PLATE.verdigris, pts: cyc, ts: cumTime(cyc) },
      { name: "Parabola", color: PLATE.brass, pts: para, ts: cumTime(para) },
      { name: "Straight", color: PLATE.copper, pts: line, ts: cumTime(line) },
    ];
  }

  function drawAxes(dx, dy, mapX, mapY) {
    ctx.strokeStyle = PLATE.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    const xSteps = Math.max(2, Math.round(dx));
    for (let i = 0; i <= xSteps; i++) {
      const gx = (dx * i) / xSteps;
      ctx.moveTo(mapX(gx), mapY(0));
      ctx.lineTo(mapX(gx), mapY(dy));
    }
    const ySteps = Math.max(2, Math.round(dy));
    for (let j = 0; j <= ySteps; j++) {
      const gy = (dy * j) / ySteps;
      ctx.moveTo(mapX(0), mapY(gy));
      ctx.lineTo(mapX(dx), mapY(gy));
    }
    ctx.stroke();

    // Start (A) and finish (B) reference markers
    ctx.fillStyle = PLATE.ink;
    ctx.font = "italic 14px Georgia, serif";
    ctx.textAlign = "right";
    ctx.fillText("A", mapX(0) - 12, mapY(0) + 5);
    ctx.textAlign = "left";
    ctx.fillText("B", mapX(dx) + 12, mapY(dy) + 5);

    ctx.fillStyle = PLATE.muted;
    ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
    ctx.textAlign = "left";
    ctx.fillText("(0, 0)", mapX(0) + 6, mapY(0) - 12);
    ctx.textAlign = "right";
    ctx.fillText(`(${dx.toFixed(1)}, ${dy.toFixed(2)}) m`, mapX(dx) - 4, mapY(dy) + 20);
  }

  function drawScene(tracks, dx, dy, tSim) {
    ctx.fillStyle = PLATE.paper;
    ctx.fillRect(0, 0, cv.width, cv.height);

    const pad = 52;
    const maxY = Math.max(dy, ...tracks.flatMap((tr) => tr.pts.map((p) => p[1])));
    const scale = Math.min((cv.width - 2 * pad) / dx, (cv.height - 2 * pad) / maxY);
    const offsetX = (cv.width - dx * scale) / 2;
    const offsetY = pad;
    const mapX = (x) => offsetX + x * scale;
    const mapY = (y) => offsetY + y * scale;

    drawAxes(dx, dy, mapX, mapY);

    tracks.forEach((tr) => {
      ctx.beginPath();
      tr.pts.forEach(([x, y], i) => {
        if (i === 0) ctx.moveTo(mapX(x), mapY(y));
        else ctx.lineTo(mapX(x), mapY(y));
      });
      ctx.strokeStyle = tr.color;
      ctx.lineWidth = tr.name === "Cycloid" ? 3.5 : 2.5;
      ctx.stroke();

      // Interpolate ball position at tSim
      let idx = 0;
      while (idx < tr.ts.length - 1 && tr.ts[idx + 1] < tSim) idx++;
      const nextIdx = Math.min(idx + 1, tr.pts.length - 1);
      const dtSeg = Math.max(1e-9, tr.ts[nextIdx] - tr.ts[idx]);
      const alpha = Math.max(0, Math.min(1, (tSim - tr.ts[idx]) / dtSeg));
      const bx = tr.pts[idx][0] + alpha * (tr.pts[nextIdx][0] - tr.pts[idx][0]);
      const by = tr.pts[idx][1] + alpha * (tr.pts[nextIdx][1] - tr.pts[idx][1]);

      ctx.fillStyle = tr.color;
      ctx.beginPath();
      ctx.arc(mapX(bx), mapY(by), 7.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = PLATE.paper;
      ctx.stroke();
    });

    const cycTime = tracks[0].ts[tracks[0].ts.length - 1];
    stats.innerHTML = tracks
      .map((tr) => {
        const total = tr.ts[tr.ts.length - 1];
        const delta = total - cycTime;
        const deltaLabel = delta < 0.0005 ? "fastest" : `+${delta.toFixed(3)} s`;
        return `<div class="stat-row"><span class="stat-name"><span class="stat-swatch" style="background:${tr.color}"></span>${tr.name}</span><span><span class="stat-time">${total.toFixed(3)} s</span> <span class="stat-delta">(${deltaLabel})</span></span></div>`;
      })
      .join("");
  }

  function updateReadouts(dx, dy) {
    vdx.textContent = dx.toFixed(1);
    vdy.textContent = dy.toFixed(2);
    if (plateMeta) plateMeta.textContent = `Δx ${dx.toFixed(1)} m · Δy ${dy.toFixed(2)} m`;
  }

  function startRace() {
    if (animId) cancelAnimationFrame(animId);
    const dx = Number(rdx.value);
    const dy = Number(rdy.value);
    updateReadouts(dx, dy);
    const tracks = buildTracks(dx, dy);
    const maxT = Math.max(...tracks.map((tr) => tr.ts[tr.ts.length - 1]));
    const tStart = performance.now();
    function step(now) {
      const elapsed = (now - tStart) / 1000;
      drawScene(tracks, dx, dy, Math.min(elapsed, maxT));
      if (elapsed < maxT) {
        animId = requestAnimationFrame(step);
      } else {
        animId = null;
      }
    }
    animId = requestAnimationFrame(step);
  }

  function renderStatic() {
    if (animId) {
      cancelAnimationFrame(animId);
      animId = null;
    }
    const dx = Number(rdx.value);
    const dy = Number(rdy.value);
    updateReadouts(dx, dy);
    drawScene(buildTracks(dx, dy), dx, dy, 0);
  }

  rdx.addEventListener("input", renderStatic);
  rdy.addEventListener("input", renderStatic);
  document.getElementById("raceBtn").addEventListener("click", startRace);
  if (resetBtn) resetBtn.addEventListener("click", renderStatic);
  renderStatic();
})();
