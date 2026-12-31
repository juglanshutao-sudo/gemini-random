(() => {
  const G = 9.80665;
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const rdx = document.getElementById("rdx");
  const rdy = document.getElementById("rdy");
  const vdx = document.getElementById("vdx");
  const vdy = document.getElementById("vdy");
  const stats = document.getElementById("stats");
  let animId = null;

  function solveCycloid(dx, dy) {
    let lo = 1e-6, hi = 2 * Math.PI - 1e-6;
    const target = dx / dy;
    for (let i = 0; i < 80; i++) {
      const m = 0.5 * (lo + hi);
      if ((m - Math.sin(m)) / (1 - Math.cos(m)) < target) lo = m; else hi = m;
    }
    const thetaEnd = 0.5 * (lo + hi);
    return { R: dy / (1 - Math.cos(thetaEnd)), thetaEnd };
  }

  function buildTracks(dx, dy) {
    const { R, thetaEnd } = solveCycloid(dx, dy);
    const N = 200;
    const cyc = [], para = [], line = [];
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
      { name: "Cycloid", color: "#34d399", pts: cyc, ts: cumTime(cyc) },
      { name: "Parabola", color: "#fbbf24", pts: para, ts: cumTime(para) },
      { name: "Straight", color: "#f87171", pts: line, ts: cumTime(line) },
    ];
  }

  function drawScene(tracks, dx, dy, tSim) {
    ctx.clearRect(0, 0, cv.width, cv.height);
    const pad = 45;
    const maxY = Math.max(dy, ...tracks.flatMap((tr) => tr.pts.map((p) => p[1])));
    const scale = Math.min((cv.width - 2 * pad) / dx, (cv.height - 2 * pad) / maxY);
    const mapX = (x) => pad + x * scale;
    const mapY = (y) => pad + y * scale;

    tracks.forEach((tr) => {
      ctx.beginPath();
      tr.pts.forEach(([x, y], i) => {
        if (i === 0) ctx.moveTo(mapX(x), mapY(y)); else ctx.lineTo(mapX(x), mapY(y));
      });
      ctx.strokeStyle = tr.color;
      ctx.lineWidth = 3;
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
      ctx.beginPath(); ctx.arc(mapX(bx), mapY(by), 8, 0, Math.PI * 2); ctx.fill();
    });

    stats.innerHTML = tracks
      .map((tr) => `${tr.name.padEnd(9, " ")}: ${tr.ts[tr.ts.length - 1].toFixed(3)} s`)
      .join("<br>");
  }

  function startRace() {
    if (animId) cancelAnimationFrame(animId);
    const dx = Number(rdx.value), dy = Number(rdy.value);
    vdx.textContent = dx.toFixed(1);
    vdy.textContent = dy.toFixed(2);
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
    if (animId) { cancelAnimationFrame(animId); animId = null; }
    const dx = Number(rdx.value), dy = Number(rdy.value);
    vdx.textContent = dx.toFixed(1);
    vdy.textContent = dy.toFixed(2);
    drawScene(buildTracks(dx, dy), dx, dy, 0);
  }

  rdx.addEventListener("input", renderStatic);
  rdy.addEventListener("input", renderStatic);
  document.getElementById("raceBtn").addEventListener("click", startRace);
  renderStatic();
})();
