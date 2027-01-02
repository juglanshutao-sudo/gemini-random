const cv = document.getElementById("loom");
const ctx = cv.getContext("2d");
const rbEl = document.getElementById("rb");
const cbEl = document.getElementById("cb");
const rbLenEl = document.getElementById("rbLen");
const cbLenEl = document.getElementById("cbLen");
const rowStrip = document.getElementById("rowStrip");
const colStrip = document.getElementById("colStrip");
const statGrid = document.getElementById("statGrid");
const statStitches = document.getElementById("statStitches");
const statBalance = document.getElementById("statBalance");

const optColor = document.getElementById("optColor");
const optWeave = document.getElementById("optWeave");
const optTicks = document.getElementById("optTicks");

const THEME = {
  clothDeep: "#0F1B2E",
  clothMid: "#233B61",
  aizomeBg: "#16263E",
  cotton: "#F5F1E6",
  madder: "#E11D48",
  muted: "#CBD5E1",
};

const PRESETS = {
  classic: {
    r: "10110100110101101001",
    c: "01101011001011010110",
  },
  diamond: {
    r: "10101010101010101010",
    c: "01010101010101010101",
  },
  cross: {
    r: "11001100110011001100",
    c: "11001100110011001100",
  },
  stripes: {
    r: "10111010001011101000",
    c: "00110011001100110011",
  },
};

const MARGIN = 44;
let lastLayout = null;

function parseBits(value) {
  return value.replace(/[^01]/g, "").split("").map(Number);
}

function renderBitStrip(container, bits, axisLabel, onToggle) {
  container.innerHTML = "";
  bits.forEach((bit, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = bit === 1 ? "bit-btn is-one" : "bit-btn";
    btn.textContent = String(bit);
    btn.setAttribute("aria-label", `${axisLabel} ${idx + 1}: ${bit}`);
    btn.setAttribute("aria-pressed", String(bit === 1));
    btn.addEventListener("click", () => onToggle(idx));
    container.appendChild(btn);
  });
}

function computeColoring(rb, cb) {
  const rows = rb.length - 1;
  const cols = cb.length - 1;
  const col = Array.from({ length: rows }, () => Array(cols).fill(0));
  let ones = 0;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      if (c > 0) {
        col[r][c] = col[r][c - 1] ^ ((r & 1) === (cb[c] & 1) ? 1 : 0);
      } else if (r > 0) {
        col[r][0] = col[r - 1][0] ^ ((0 & 1) === (rb[r] & 1) ? 1 : 0);
      }
      if (col[r][c] === 1) ones++;
    }
  }
  return { col, rows, cols, ones };
}

function draw() {
  const rb = parseBits(rbEl.value);
  const cb = parseBits(cbEl.value);

  rbLenEl.textContent = `${rb.length} bits`;
  cbLenEl.textContent = `${cb.length} bits`;

  renderBitStrip(rowStrip, rb, "Row", (idx) => {
    rb[idx] = rb[idx] ^ 1;
    rbEl.value = rb.join("");
    draw();
  });

  renderBitStrip(colStrip, cb, "Column", (idx) => {
    cb[idx] = cb[idx] ^ 1;
    cbEl.value = cb.join("");
    draw();
  });

  ctx.clearRect(0, 0, cv.width, cv.height);
  ctx.fillStyle = THEME.clothDeep;
  ctx.fillRect(0, 0, cv.width, cv.height);

  if (rb.length < 2 || cb.length < 2) {
    lastLayout = null;
    ctx.fillStyle = THEME.muted;
    ctx.font = "15px system-ui, sans-serif";
    ctx.fillText("Enter at least 2 binary digits (0/1) for both rows and columns.", 28, 48);
    statGrid.textContent = "—";
    statStitches.textContent = "0";
    statBalance.textContent = "—";
    return;
  }

  const usableW = cv.width - MARGIN * 2;
  const usableH = cv.height - MARGIN * 2;
  const cell = Math.min(usableW / (cb.length - 1), usableH / (rb.length - 1));
  const gridW = (cb.length - 1) * cell;
  const gridH = (rb.length - 1) * cell;
  const ox = MARGIN + (usableW - gridW) / 2;
  const oy = MARGIN + (usableH - gridH) / 2;
  lastLayout = { ox, oy, cell, rbLen: rb.length, cbLen: cb.length };

  const { col, rows, cols, ones } = computeColoring(rb, cb);

  // Bipartite 2-coloring dual regions
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      if (optColor.checked) {
        ctx.fillStyle = col[r][c] ? THEME.clothMid : THEME.clothDeep;
      } else {
        ctx.fillStyle = THEME.aizomeBg;
      }
      ctx.fillRect(ox + c * cell, oy + r * cell, cell + 0.4, cell + 0.4);
    }
  }

  // Tactile woven linen grain overlay
  if (optWeave.checked) {
    ctx.strokeStyle = "rgba(245, 241, 230, 0.045)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let gx = ox; gx <= ox + gridW; gx += 6) {
      ctx.moveTo(gx, oy);
      ctx.lineTo(gx, oy + gridH);
    }
    for (let gy = oy; gy <= oy + gridH; gy += 6) {
      ctx.moveTo(ox, gy);
      ctx.lineTo(ox + gridW, gy);
    }
    ctx.stroke();
  }

  // Cotton running stitches
  let stitchCount = 0;
  ctx.strokeStyle = THEME.cotton;
  ctx.lineWidth = Math.max(1.6, Math.min(2.8, cell * 0.11));
  ctx.lineCap = "round";
  ctx.beginPath();
  for (let r = 0; r < rb.length; r++) {
    for (let c = 0; c < cols; c++) {
      if ((c & 1) === (rb[r] & 1)) {
        const yPos = oy + r * cell;
        ctx.moveTo(ox + c * cell, yPos);
        ctx.lineTo(ox + (c + 1) * cell, yPos);
        stitchCount++;
      }
    }
  }
  for (let c = 0; c < cb.length; c++) {
    for (let r = 0; r < rows; r++) {
      if ((r & 1) === (cb[c] & 1)) {
        const xPos = ox + c * cell;
        ctx.moveTo(xPos, oy + r * cell);
        ctx.lineTo(xPos, oy + (r + 1) * cell);
        stitchCount++;
      }
    }
  }
  ctx.stroke();

  // Madder-red selvedge parity markers along top and left edges
  if (optTicks.checked) {
    const tickRadius = Math.max(3, Math.min(5.5, cell * 0.2));
    for (let r = 0; r < rb.length; r++) {
      const yPos = oy + r * cell;
      ctx.beginPath();
      ctx.arc(ox - 16, yPos, tickRadius, 0, Math.PI * 2);
      ctx.fillStyle = rb[r] === 1 ? THEME.madder : "rgba(245, 241, 230, 0.2)";
      ctx.fill();
    }
    for (let c = 0; c < cb.length; c++) {
      const xPos = ox + c * cell;
      ctx.beginPath();
      ctx.arc(xPos, oy - 16, tickRadius, 0, Math.PI * 2);
      ctx.fillStyle = cb[c] === 1 ? THEME.madder : "rgba(245, 241, 230, 0.2)";
      ctx.fill();
    }
  }

  // Outer stitched border frame
  ctx.strokeStyle = "rgba(245, 241, 230, 0.35)";
  ctx.lineWidth = 1;
  ctx.strokeRect(ox, oy, gridW, gridH);

  const totalCells = rows * cols;
  const pct = totalCells > 0 ? Math.round((ones / totalCells) * 100) : 0;
  statGrid.textContent = `${rb.length} × ${cb.length}`;
  statStitches.textContent = String(stitchCount);
  statBalance.textContent = `${pct}%`;
}

// Click selvedge parity markers on the canvas to toggle bits directly
cv.addEventListener("click", (e) => {
  if (!lastLayout) return;
  const rect = cv.getBoundingClientRect();
  const sx = ((e.clientX - rect.left) / rect.width) * cv.width;
  const sy = ((e.clientY - rect.top) / rect.height) * cv.height;
  const { ox, oy, cell, rbLen, cbLen } = lastLayout;
  const rb = parseBits(rbEl.value);
  const cb = parseBits(cbEl.value);

  if (sx < ox && sx > ox - 36 && sy >= oy - cell / 2 && sy <= oy + (rbLen - 0.5) * cell) {
    const r = Math.round((sy - oy) / cell);
    if (r >= 0 && r < rb.length) {
      rb[r] = rb[r] ^ 1;
      rbEl.value = rb.join("");
      draw();
    }
  } else if (sy < oy && sy > oy - 36 && sx >= ox - cell / 2 && sx <= ox + (cbLen - 0.5) * cell) {
    const c = Math.round((sx - ox) / cell);
    if (c >= 0 && c < cb.length) {
      cb[c] = cb[c] ^ 1;
      cbEl.value = cb.join("");
      draw();
    }
  }
});

function exportSvg() {
  const rb = parseBits(rbEl.value);
  const cb = parseBits(cbEl.value);
  if (rb.length < 2 || cb.length < 2) return;
  const cell = 24;
  const pad = 20;
  const rows = rb.length - 1;
  const cols = cb.length - 1;
  const width = cols * cell + pad * 2;
  const height = rows * cell + pad * 2;
  const { col } = computeColoring(rb, cb);

  const parts = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}">`,
    `<rect width="${width}" height="${height}" fill="${THEME.clothDeep}"/>`,
  ];

  if (optColor.checked) {
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        if (col[r][c]) {
          parts.push(`<rect x="${pad + c * cell}" y="${pad + r * cell}" width="${cell}" height="${cell}" fill="${THEME.clothMid}"/>`);
        }
      }
    }
  }

  const segs = [];
  for (let r = 0; r < rb.length; r++) {
    for (let c = 0; c < cols; c++) {
      if ((c & 1) === (rb[r] & 1)) {
        segs.push(`M${pad + c * cell},${pad + r * cell}L${pad + (c + 1) * cell},${pad + r * cell}`);
      }
    }
  }
  for (let c = 0; c < cb.length; c++) {
    for (let r = 0; r < rows; r++) {
      if ((r & 1) === (cb[c] & 1)) {
        segs.push(`M${pad + c * cell},${pad + r * cell}L${pad + c * cell},${pad + (r + 1) * cell}`);
      }
    }
  }
  parts.push(`<path d="${segs.join(" ")}" stroke="${THEME.cotton}" stroke-width="2.2" stroke-linecap="round" fill="none"/>`);
  parts.push("</svg>");

  const blob = new Blob([parts.join("\n")], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "hitomezashi_sashiko.svg";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 100);
}

rbEl.addEventListener("input", draw);
cbEl.addEventListener("input", draw);
optColor.addEventListener("change", draw);
optWeave.addEventListener("change", draw);
optTicks.addEventListener("change", draw);

document.getElementById("btnRand").addEventListener("click", () => {
  rbEl.value = Array.from({ length: 20 }, () => (Math.random() < 0.5 ? "0" : "1")).join("");
  cbEl.value = Array.from({ length: 20 }, () => (Math.random() < 0.5 ? "0" : "1")).join("");
  draw();
});

document.getElementById("btnInvert").addEventListener("click", () => {
  rbEl.value = parseBits(rbEl.value).map((b) => b ^ 1).join("");
  cbEl.value = parseBits(cbEl.value).map((b) => b ^ 1).join("");
  draw();
});

document.getElementById("btnSvg").addEventListener("click", exportSvg);

document.querySelectorAll(".btn-chip").forEach((btn) => {
  btn.addEventListener("click", () => {
    const preset = PRESETS[btn.dataset.preset];
    if (!preset) return;
    rbEl.value = preset.r;
    cbEl.value = preset.c;
    draw();
  });
});

draw();
