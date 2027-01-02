(() => {
  "use strict";

  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");

  const nSlider = document.getElementById("nSlider");
  const zSlider = document.getElementById("zSlider");
  const xSlider = document.getElementById("xSlider");
  const nVal = document.getElementById("nVal");
  const zVal = document.getElementById("zVal");
  const xVal = document.getElementById("xVal");
  const chkArcs = document.getElementById("chkArcs");
  const chkMediants = document.getElementById("chkMediants");
  const chkLabels = document.getElementById("chkLabels");
  const inspectorEl = document.getElementById("inspector");
  const statsEl = document.getElementById("stats");
  const seqTitle = document.getElementById("seqTitle");
  const seqList = document.getElementById("seqList");
  const btnReset = document.getElementById("btnReset");
  const presetBtns = Array.from(document.querySelectorAll(".preset-btn"));

  let lastSeq = [];
  let drawnCircles = [];
  let selectedIdx = -1;

  function farey(n) {
    let a = 0, b = 1, c = 1, d = n;
    const out = [[a, b]];
    while (c <= n) {
      const k = Math.floor((n + b) / d);
      const na = c, nb = d, nc = k * c - a, nd = k * d - b;
      a = na; b = nb; c = nc; d = nd;
      out.push([a, b]);
    }
    return out;
  }

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const r = cv.getBoundingClientRect();
    const w = Math.max(280, Math.floor(r.width));
    const h = Math.max(220, Math.floor(r.height));
    cv.width = Math.floor(w * dpr);
    cv.height = Math.floor(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
  }

  function updateInspector(idx, n) {
    if (idx < 0 || idx >= lastSeq.length) {
      inspectorEl.textContent = "Hover or tap a circle to inspect its radius, Farey neighbors, and unimodular determinant.";
      return;
    }
    const [p, q] = lastSeq[idx];
    const dec = (p / q).toFixed(5);
    const rad = (1 / (2 * q * q)).toFixed(5);
    const lines = [
      `Fraction: ${p}/${q}  (≈ ${dec})`,
      `Circle radius: 1/(2·${q}²) = ${rad}`,
      `Role: ${q === n ? `Order-${n} mediant` : `Persists from F_${q}`}`
    ];
    if (idx > 0 && idx < lastSeq.length - 1) {
      const [lp, lq] = lastSeq[idx - 1];
      const [rp, rq] = lastSeq[idx + 1];
      const detL = Math.abs(lp * q - p * lq);
      const detR = Math.abs(p * rq - rp * q);
      lines.push(`Neighbors: ${lp}/${lq}  and  ${rp}/${rq}`);
      lines.push(`Mediant: (${lp}+${rp})/(${lq}+${rq}) = ${lp + rp}/${lq + rq}`);
      lines.push(`Det check: |ΔL|=${detL}, |ΔR|=${detR}`);
    } else if (idx === 0 && lastSeq.length > 1) {
      const [rp, rq] = lastSeq[1];
      lines.push(`Right neighbor: ${rp}/${rq}`);
    } else if (idx === lastSeq.length - 1 && lastSeq.length > 1) {
      const [lp, lq] = lastSeq[idx - 1];
      lines.push(`Left neighbor: ${lp}/${lq}`);
    }
    inspectorEl.textContent = lines.join("\n");
  }

  function renderSequenceStrip(seq, n) {
    seqTitle.textContent = `F_${n}`;
    const limit = 160;
    const shown = seq.slice(0, limit);
    const frag = document.createDocumentFragment();
    shown.forEach(([p, q], i) => {
      const span = document.createElement("span");
      span.className = "frac-chip";
      if (q === n && chkMediants.checked) span.classList.add("is-order-n");
      if (i === selectedIdx) span.classList.add("is-selected");
      span.textContent = `${p}/${q}`;
      frag.appendChild(span);
    });
    if (seq.length > limit) {
      const more = document.createElement("span");
      more.className = "frac-chip";
      more.textContent = `… (+${seq.length - limit} more)`;
      frag.appendChild(more);
    }
    seqList.innerHTML = "";
    seqList.appendChild(frag);
  }

  function draw() {
    const r = cv.getBoundingClientRect();
    const w = r.width;
    const h = r.height;
    if (w <= 0 || h <= 0) return;

    const n = parseInt(nSlider.value, 10);
    const zoom = parseFloat(zSlider.value);
    const centerX = parseFloat(xSlider.value);

    nVal.textContent = String(n);
    zVal.textContent = `${zoom.toFixed(1)}x`;
    xVal.textContent = centerX.toFixed(2);

    ctx.clearRect(0, 0, w, h);

    // Subtle archival ruling grid
    const scale = w * 0.86 * zoom;
    const baseY = h * 0.87;
    const toX = (x) => w / 2 + (x - centerX) * scale;
    const toY = (y) => baseY - y * scale;

    ctx.strokeStyle = "rgba(156, 142, 121, 0.22)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let t = 0; t <= 10; t++) {
      const gx = toX(t / 10);
      if (gx >= 0 && gx <= w) {
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, baseY);
      }
    }
    ctx.stroke();

    // Real axis baseline
    ctx.strokeStyle = "#1D232A";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(0, baseY + 0.5);
    ctx.lineTo(w, baseY + 0.5);
    ctx.stroke();

    // Axis ticks at major fractions
    const tickFracs = [[0, "0"], [1 / 4, "1/4"], [1 / 2, "1/2"], [3 / 4, "3/4"], [1, "1"]];
    ctx.fillStyle = "#4F5965";
    ctx.font = '11px ui-monospace, "SFMono-Regular", Menlo, monospace';
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    for (const [val, label] of tickFracs) {
      const tx = toX(val);
      if (tx < -10 || tx > w + 10) continue;
      ctx.beginPath();
      ctx.moveTo(tx, baseY);
      ctx.lineTo(tx, baseY + 6);
      ctx.stroke();
      ctx.fillText(label, tx, baseY + 9);
    }

    const seq = farey(n);
    lastSeq = seq;
    if (selectedIdx >= seq.length) selectedIdx = -1;
    drawnCircles = [];

    // Optional tangency arcs connecting adjacent Farey fraction centers
    if (chkArcs.checked) {
      ctx.strokeStyle = "rgba(29, 78, 216, 0.22)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let i = 0; i < seq.length - 1; i++) {
        const [p1, q1] = seq[i];
        const [p2, q2] = seq[i + 1];
        const r1 = 1 / (2 * q1 * q1);
        const r2 = 1 / (2 * q2 * q2);
        const x1 = toX(p1 / q1), y1 = toY(r1);
        const x2 = toX(p2 / q2), y2 = toY(r2);
        if ((x1 < -50 && x2 < -50) || (x1 > w + 50 && x2 > w + 50)) continue;
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
      }
      ctx.stroke();
    }

    // Ford circles
    for (let i = 0; i < seq.length; i++) {
      const [p, q] = seq[i];
      const rad = 1 / (2 * q * q);
      const cx = toX(p / q);
      const cy = toY(rad);
      const pr = rad * scale;

      if (cx + pr < -4 || cx - pr > w + 4 || pr < 0.45) continue;

      const isMediantN = q === n && chkMediants.checked;
      const isSelected = i === selectedIdx;
      drawnCircles.push({ idx: i, cx, cy, pr });

      ctx.beginPath();
      ctx.arc(cx, cy, pr, 0, Math.PI * 2);

      if (isSelected) {
        ctx.fillStyle = "rgba(29, 78, 216, 0.22)";
        ctx.strokeStyle = "#1D4ED8";
        ctx.lineWidth = 2.4;
      } else if (isMediantN) {
        ctx.fillStyle = "rgba(161, 98, 7, 0.14)";
        ctx.strokeStyle = "#A16207";
        ctx.lineWidth = 1.5;
      } else {
        ctx.fillStyle = "rgba(29, 78, 216, 0.08)";
        ctx.strokeStyle = "#1D4ED8";
        ctx.lineWidth = 1.25;
      }

      ctx.fill();
      ctx.stroke();

      if (chkLabels.checked && pr > 17) {
        ctx.fillStyle = isMediantN && !isSelected ? "#713F12" : "#1D232A";
        ctx.font = `${pr > 34 ? 13 : 11}px Georgia, serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(`${p}/${q}`, cx, cy);
      }
    }

    statsEl.textContent = `Farey Order F_${n}: ${seq.length} fractions\nFor adjacent pairs (p₁/q₁, p₂/q₂): |p₁q₂ − p₂q₁| = 1`;
    updateInspector(selectedIdx, n);
    renderSequenceStrip(seq, n);
  }

  function pickCircle(clientX, clientY) {
    const r = cv.getBoundingClientRect();
    const x = clientX - r.left;
    const y = clientY - r.top;
    let best = -1;
    let bestRad = Infinity;
    for (const c of drawnCircles) {
      const dist = Math.hypot(x - c.cx, y - c.cy);
      if (dist <= Math.max(c.pr, 8) && c.pr < bestRad) {
        best = c.idx;
        bestRad = c.pr;
      }
    }
    return best;
  }

  cv.addEventListener("pointermove", (e) => {
    const hit = pickCircle(e.clientX, e.clientY);
    if (hit !== -1 && hit !== selectedIdx) {
      selectedIdx = hit;
      draw();
    }
  });

  cv.addEventListener("pointerdown", (e) => {
    const hit = pickCircle(e.clientX, e.clientY);
    selectedIdx = hit;
    draw();
  });

  [nSlider, zSlider, xSlider].forEach((el) => el.addEventListener("input", draw));
  [chkArcs, chkMediants, chkLabels].forEach((el) => el.addEventListener("change", draw));

  presetBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      xSlider.value = btn.dataset.x;
      zSlider.value = btn.dataset.z;
      draw();
    });
  });

  btnReset.addEventListener("click", () => {
    nSlider.value = "12";
    zSlider.value = "1";
    xSlider.value = "0.5";
    selectedIdx = -1;
    draw();
  });

  window.addEventListener("resize", resize);
  resize();
})();
