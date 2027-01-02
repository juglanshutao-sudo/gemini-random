(function () {
  "use strict";

  const cv = document.getElementById("knot-cv");
  const ctx = cv.getContext("2d");
  const colsSl = document.getElementById("cols-sl");
  const rowsSl = document.getElementById("rows-sl");
  const wSl = document.getElementById("w-sl");
  const palSel = document.getElementById("pal-sel");
  const colsV = document.getElementById("cols-v");
  const rowsV = document.getElementById("rows-v");
  const wV = document.getElementById("w-v");
  const gcdPill = document.getElementById("gcd-pill");

  const PALETTES = {
    kells: { bg: "#FAF5E8", rib: "#166534", border: "#92400E", core: "#D9F99D" },
    lapis: { bg: "#F7F4EC", rib: "#1D4ED8", border: "#991B1B", core: "#DBEAFE" },
    iron:  { bg: "#F6F2E9", rib: "#292524", border: "#78350F", core: "#E7E5E4" }
  };

  function gcd(a, b) { return b === 0 ? a : gcd(b, a % b); }

  function render() {
    const m = parseInt(colsSl.value, 10);
    const n = parseInt(rowsSl.value, 10);
    const rw = parseInt(wSl.value, 10);
    const pal = PALETTES[palSel.value];
    colsV.textContent = String(m);
    rowsV.textContent = String(n);
    wV.textContent = String(rw);

    const g = gcd(m, n);
    gcdPill.textContent = `${g} ${g === 1 ? "Unbroken Strand" : "Interlinked Strands"} · gcd(${m}, ${n}) = ${g}`;

    const W = cv.width, H = cv.height;
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, W, H);

    const cell = Math.min((W - 80) / m, (H - 80) / n);
    const ox = (W - m * cell) / 2;
    const oy = (H - n * cell) / 2;

    const strokeRibbon = (x1, y1, x2, y2) => {
      ctx.lineCap = "round";
      ctx.strokeStyle = pal.bg;
      ctx.lineWidth = rw + 8;
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();

      ctx.strokeStyle = pal.border;
      ctx.lineWidth = rw + 3;
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();

      ctx.strokeStyle = pal.rib;
      ctx.lineWidth = rw - 2;
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();

      ctx.strokeStyle = pal.core;
      ctx.lineWidth = Math.max(1.5, rw * 0.14);
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
    };

    // Draw alternating diagonal crossings across every lattice cell
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < m; c++) {
        const x0 = ox + c * cell, y0 = oy + r * cell;
        const x1 = x0 + cell, y1 = y0 + cell;
        const overDiag = r % 2 === 0;
        if (overDiag) {
          strokeRibbon(x0, y1, x1, y0);
          strokeRibbon(x0, y0, x1, y1);
        } else {
          strokeRibbon(x0, y0, x1, y1);
          strokeRibbon(x0, y1, x1, y0);
        }
      }
    }

    // Outer illuminated frame
    ctx.strokeStyle = pal.border;
    ctx.lineWidth = 3;
    ctx.strokeRect(ox - 12, oy - 12, m * cell + 24, n * cell + 24);
  }

  [colsSl, rowsSl, wSl, palSel].forEach(el => el.addEventListener("input", render));
  render();
})();
