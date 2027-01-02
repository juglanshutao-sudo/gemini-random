(() => {
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const nInput = document.getElementById("nInput");
  const nLabel = document.getElementById("nLabel");
  const metaEl = document.getElementById("meta");
  const playBtn = document.getElementById("playBtn");
  const stepBtn = document.getElementById("stepBtn");
  const resetBtn = document.getElementById("resetBtn");
  const speedSelect = document.getElementById("speedSelect");
  const lastMoveReadout = document.getElementById("lastMoveReadout");
  const ledgerBody = document.getElementById("ledgerBody");
  const kpiOpt = document.getElementById("kpiOpt");
  const kpiSplit = document.getElementById("kpiSplit");
  const kpiThree = document.getElementById("kpiThree");
  const kpiSaved = document.getElementById("kpiSaved");
  const progressText = document.getElementById("progressText");
  const progressFill = document.getElementById("progressFill");

  const MAX_N = 12;
  const DISC_PALETTE = [
    { fill: "#B84C2C", top: "#D46E4E", rim: "#7A2E17" }, // terracotta
    { fill: "#C28A22", top: "#DDA846", rim: "#805910" }, // ochre
    { fill: "#236B68", top: "#3A8F8B", rim: "#144442" }, // temple teal
    { fill: "#8C3B24", top: "#B4593F", rim: "#562011" }, // lacquer sienna
    { fill: "#5C734B", top: "#7D9668", rim: "#3A4A2F" }, // moss jade
    { fill: "#9E6D3B", top: "#C0905A", rim: "#63411F" }, // warm amber
  ];

  let n = 6;
  let pegs = [[], [], [], []];
  let moves = [];
  let stepIdx = 0;
  let timer = null;
  let rafId = null;
  let bestSplit = 1;
  let lastMove = null;
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  function buildTable(maxN) {
    const dp = new Array(maxN + 1).fill(0);
    const sp = new Array(maxN + 1).fill(0);
    if (maxN >= 1) dp[1] = 1;
    for (let m = 2; m <= maxN; m++) {
      let best = Infinity;
      let bk = 1;
      for (let k = 1; k < m; k++) {
        const c = 2 * dp[k] + ((1 << (m - k)) - 1);
        if (c < best) {
          best = c;
          bk = k;
        }
      }
      dp[m] = best;
      sp[m] = bk;
    }
    return { dp, sp };
  }

  const masterTable = buildTable(MAX_N);

  function h3(m, s, d, a, out) {
    if (m <= 0) return;
    h3(m - 1, s, a, d, out);
    out.push([s, d]);
    h3(m - 1, a, d, s, out);
  }

  function solve4(total) {
    const { dp, sp } = buildTable(total);
    const out = [];
    function rec(m, s, d, a1, a2) {
      if (m === 0) return;
      if (m === 1) {
        out.push([s, d]);
        return;
      }
      const k = sp[m];
      rec(k, s, a1, a2, d);
      h3(m - k, s, d, a2, out);
      rec(k, a1, d, s, a2);
    }
    rec(total, 0, 3, 1, 2);
    return { moves: out, opt: dp[total], split: sp[total] };
  }

  function stopPlayback() {
    if (timer !== null) {
      clearInterval(timer);
      timer = null;
    }
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    playBtn.textContent = "Play Optimal";
    playBtn.classList.remove("playing");
  }

  function updateReadouts() {
    const threePeg = (1 << n) - 1;
    const savedPct = threePeg > 0 ? ((threePeg - moves.length) / threePeg) * 100 : 0;
    nLabel.textContent = String(n);
    metaEl.textContent = `4-Peg Optimal: ${moves.length} (k*=${bestSplit}) vs 3-Peg: ${threePeg} | Step: ${stepIdx}/${moves.length}`;
    kpiOpt.textContent = String(moves.length);
    kpiSplit.textContent = String(bestSplit);
    kpiThree.textContent = String(threePeg);
    kpiSaved.textContent = `${savedPct.toFixed(1)}%`;
    progressText.textContent = `${stepIdx} / ${moves.length}`;
    const pct = moves.length > 0 ? (stepIdx / moves.length) * 100 : 0;
    progressFill.style.width = `${pct.toFixed(1)}%`;

    if (stepIdx === 0) {
      lastMoveReadout.textContent = `Ready · All ${n} discs stacked on Peg 1`;
    } else if (lastMove) {
      lastMoveReadout.textContent = `Move ${stepIdx}: Disc ${lastMove.disk} · Peg ${lastMove.from + 1} → Peg ${lastMove.to + 1}`;
    }

    if (stepIdx >= moves.length && moves.length > 0) {
      lastMoveReadout.textContent = `Solved in ${moves.length} optimal moves (saved ${threePeg - moves.length} vs 3-peg)`;
    }

    const rows = ledgerBody.querySelectorAll("tr");
    rows.forEach((tr) => {
      const rowN = Number(tr.dataset.n);
      tr.classList.toggle("active", rowN === n);
      tr.setAttribute("aria-selected", rowN === n ? "true" : "false");
    });
  }

  function buildLedger() {
    ledgerBody.innerHTML = "";
    for (let m = 1; m <= MAX_N; m++) {
      const opt = masterTable.dp[m];
      const sp = masterTable.sp[m] || 1;
      const three = (1 << m) - 1;
      const saved = three > 0 ? ((three - opt) / three) * 100 : 0;

      const tr = document.createElement("tr");
      tr.dataset.n = String(m);

      const tdN = document.createElement("td");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "ledger-row-btn";
      btn.textContent = String(m);
      btn.setAttribute("aria-label", `Load ${m} discs, optimal ${opt} moves`);
      tdN.appendChild(btn);

      const tdK = document.createElement("td");
      tdK.textContent = m === 1 ? "—" : String(sp);
      const tdOpt = document.createElement("td");
      tdOpt.textContent = String(opt);
      const tdThree = document.createElement("td");
      tdThree.textContent = String(three);
      const tdSav = document.createElement("td");
      tdSav.textContent = m === 1 ? "0%" : `${saved.toFixed(0)}%`;

      tr.append(tdN, tdK, tdOpt, tdThree, tdSav);
      tr.addEventListener("click", () => {
        nInput.value = String(m);
        reset();
      });
      ledgerBody.appendChild(tr);
    }
  }

  function reset() {
    stopPlayback();
    n = parseInt(nInput.value, 10);
    pegs = [[], [], [], []];
    for (let d = n; d >= 1; d--) pegs[0].push(d);
    const res = solve4(n);
    moves = res.moves;
    bestSplit = res.split || 1;
    stepIdx = 0;
    lastMove = null;
    updateReadouts();
    draw();
  }

  function scheduleDraw(moveObj) {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (reducedMotion.matches || !moveObj) {
      draw();
      return;
    }
    const start = performance.now();
    const dur = Math.min(180, Number(speedSelect.value) * 0.72);
    function frame(now) {
      const t = Math.min(1, (now - start) / dur);
      const eased = 1 - Math.pow(1 - t, 3);
      draw(t < 1 ? { ...moveObj, progress: eased } : null);
      if (t < 1) {
        rafId = requestAnimationFrame(frame);
      } else {
        rafId = null;
      }
    }
    rafId = requestAnimationFrame(frame);
  }

  function doStep() {
    if (stepIdx >= moves.length) {
      stopPlayback();
      return;
    }
    const [u, v] = moves[stepIdx++];
    const disk = pegs[u].pop();
    pegs[v].push(disk);
    lastMove = {
      disk,
      from: u,
      to: v,
      fromCount: pegs[u].length,
      toCount: pegs[v].length - 1,
    };
    updateReadouts();
    scheduleDraw(lastMove);
    if (stepIdx >= moves.length) {
      stopPlayback();
    }
  }

  function drawRoundedRect(x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.lineTo(x + w - rad, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
    ctx.lineTo(x + w, y + h - rad);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
    ctx.lineTo(x + rad, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
    ctx.lineTo(x, y + rad);
    ctx.quadraticCurveTo(x, y, x + rad, y);
    ctx.closePath();
  }

  function drawDisc(cx, y, w, h, disk) {
    const swatch = DISC_PALETTE[(disk - 1) % DISC_PALETTE.length];
    const x = cx - w / 2;

    ctx.fillStyle = "rgba(38, 28, 21, 0.16)";
    drawRoundedRect(x + 2, y + 2, w, h, 5);
    ctx.fill();

    const grad = ctx.createLinearGradient(x, y, x, y + h);
    grad.addColorStop(0, swatch.top);
    grad.addColorStop(0.55, swatch.fill);
    grad.addColorStop(1, swatch.rim);
    ctx.fillStyle = grad;
    drawRoundedRect(x, y, w, h, 5);
    ctx.fill();

    ctx.strokeStyle = swatch.rim;
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.fillStyle = "rgba(247, 242, 232, 0.9)";
    ctx.font = "700 10px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    if (h >= 14) {
      ctx.fillText(String(disk), cx, y + h / 2 + 0.5);
    }
  }

  function draw(flight) {
    const W = cv.width;
    const H = cv.height;
    ctx.clearRect(0, 0, W, H);

    // Warm parchment tabletop backdrop
    const bgGrad = ctx.createLinearGradient(0, 0, 0, H);
    bgGrad.addColorStop(0, "#F7F2E8");
    bgGrad.addColorStop(1, "#EDE3D0");
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, W, H);

    // Subtle inlaid drafting rule line
    ctx.strokeStyle = "rgba(176, 137, 67, 0.25)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(28, 52);
    ctx.lineTo(W - 28, 52);
    ctx.stroke();

    const baseY = 338;
    const pegTopY = 88;
    const pegSpacing = W / 4;
    const discH = n <= 9 ? 19 : 16;
    const discGap = 2;

    // Brass pegs
    for (let p = 0; p < 4; p++) {
      const cx = pegSpacing * (p + 0.5);
      const isSource = lastMove && lastMove.from === p;
      const isDest = lastMove && lastMove.to === p;

      // Brass collar at base
      ctx.fillStyle = "#8C6929";
      drawRoundedRect(cx - 22, baseY - 6, 44, 6, 2);
      ctx.fill();

      // Peg shaft
      const pegGrad = ctx.createLinearGradient(cx - 6, 0, cx + 6, 0);
      pegGrad.addColorStop(0, "#8A682C");
      pegGrad.addColorStop(0.35, "#E0C47F");
      pegGrad.addColorStop(0.65, "#B08943");
      pegGrad.addColorStop(1, "#6E501C");
      ctx.fillStyle = pegGrad;
      drawRoundedRect(cx - 5.5, pegTopY, 11, baseY - pegTopY, 4);
      ctx.fill();

      // Brass finial cap
      ctx.fillStyle = "#C9A355";
      ctx.beginPath();
      ctx.arc(cx, pegTopY + 2, 7.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#6E501C";
      ctx.lineWidth = 1;
      ctx.stroke();

      // Label plate beneath base
      ctx.fillStyle = isDest ? "#236B68" : isSource ? "#B84C2C" : "#5F4D3E";
      ctx.font = "700 12px ui-monospace, SFMono-Regular, Menlo, monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "alphabetic";
      const tag = p === 0 ? "PEG 1 · SRC" : p === 3 ? "PEG 4 · DST" : `PEG ${p + 1} · AUX`;
      ctx.fillText(tag, cx, baseY + 42);
    }

    // Rosewood plinth base
    const baseGrad = ctx.createLinearGradient(0, baseY, 0, baseY + 20);
    baseGrad.addColorStop(0, "#70352A");
    baseGrad.addColorStop(0.4, "#5E2C22");
    baseGrad.addColorStop(1, "#3E1B15");
    ctx.fillStyle = baseGrad;
    drawRoundedRect(24, baseY, W - 48, 20, 4);
    ctx.fill();
    ctx.strokeStyle = "#B08943";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Draw stationary discs
    for (let p = 0; p < 4; p++) {
      const cx = pegSpacing * (p + 0.5);
      pegs[p].forEach((disk, idx) => {
        if (flight && p === flight.to && idx === pegs[p].length - 1) return;
        const w = 36 + (disk / n) * 124;
        const y = baseY - (idx + 1) * (discH + discGap) - 4;
        drawDisc(cx, y, w, discH, disk);
      });
    }

    // Draw active flying disc arc if animating
    if (flight) {
      const sx = pegSpacing * (flight.from + 0.5);
      const sy = baseY - (flight.fromCount + 1) * (discH + discGap) - 4;
      const ex = pegSpacing * (flight.to + 0.5);
      const ey = baseY - (flight.toCount + 1) * (discH + discGap) - 4;
      const t = flight.progress;
      const x = sx + (ex - sx) * t;
      const peakY = 44;
      const y = (1 - t) * (1 - t) * sy + 2 * (1 - t) * t * peakY + t * t * ey;
      const w = 36 + (flight.disk / n) * 124;

      // Subtle dashed arc trace
      ctx.save();
      ctx.strokeStyle = "rgba(35, 107, 104, 0.35)";
      ctx.lineWidth = 1.5;
      ctx.setLineDash([4, 4]);
      ctx.beginPath();
      ctx.moveTo(sx, sy + discH / 2);
      ctx.quadraticCurveTo((sx + ex) / 2, peakY + discH / 2, ex, ey + discH / 2);
      ctx.stroke();
      ctx.restore();

      drawDisc(x, y, w, discH, flight.disk);
    }

    // Header badge inside canvas
    ctx.fillStyle = "#5F4D3E";
    ctx.font = "600 12px Georgia, serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.fillText(`Optimal split k* = ${bestSplit}  ·  n = ${n} lacquered discs`, 28, 36);
  }

  nInput.addEventListener("input", reset);
  resetBtn.addEventListener("click", reset);
  stepBtn.addEventListener("click", () => {
    stopPlayback();
    doStep();
  });

  function togglePlay() {
    if (timer !== null) {
      stopPlayback();
      return;
    }
    if (stepIdx >= moves.length) {
      reset();
    }
    playBtn.textContent = "Pause";
    playBtn.classList.add("playing");
    const interval = Number(speedSelect.value);
    timer = setInterval(doStep, interval);
  }

  playBtn.addEventListener("click", togglePlay);
  speedSelect.addEventListener("change", () => {
    if (timer !== null) {
      stopPlayback();
      togglePlay();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return;
    if (e.code === "Space") {
      e.preventDefault();
      togglePlay();
    } else if (e.code === "ArrowRight") {
      e.preventDefault();
      stopPlayback();
      doStep();
    } else if (e.key === "r" || e.key === "R") {
      reset();
    }
  });

  buildLedger();
  reset();
})();
