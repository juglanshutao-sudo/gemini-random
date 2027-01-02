const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const logEl = document.getElementById("log");
const statusEl = document.getElementById("status");
let circuit = new LogicEngine.Circuit();

const COLORS = {
  pcb: "#0E2419",
  gridMinor: "rgba(242, 239, 233, 0.04)",
  gridMajor: "rgba(224, 164, 88, 0.10)",
  high: "#4FD1C5",
  low: "#6D8A7B",
  unknown: "#E0A458",
  fault: "#F26B5B",
  faultBg: "#4B1B16",
  icBody: "#10281C",
  silk: "#F2EFE9",
  silkMuted: "#B8C9BE",
  copper: "#E0A458",
};

function buildHalfAdder() {
  circuit = new LogicEngine.Circuit();
  circuit.addNode("A", "INPUT", 90, 120, 1);
  circuit.addNode("B", "INPUT", 90, 240, 0);
  circuit.addNode("G1", "XOR", 280, 120);
  circuit.addNode("G2", "AND", 280, 240);
  circuit.addNode("SUM", "OUTPUT", 480, 120);
  circuit.addNode("CARRY", "OUTPUT", 480, 240);
  circuit.connect("A", "G1", 0);
  circuit.connect("B", "G1", 1);
  circuit.connect("A", "G2", 0);
  circuit.connect("B", "G2", 1);
  circuit.connect("G1", "SUM", 0);
  circuit.connect("G2", "CARRY", 0);
}

function buildOscillator() {
  circuit = new LogicEngine.Circuit();
  circuit.addNode("N1", "NOT", 160, 180);
  circuit.addNode("N2", "NOT", 310, 180);
  circuit.addNode("N3", "NOT", 460, 180);
  circuit.connect("N1", "N2", 0);
  circuit.connect("N2", "N3", 0);
  circuit.connect("N3", "N1", 0);
}

function drawGrid(w, h) {
  const minor = 20;
  const major = 100;

  ctx.fillStyle = COLORS.pcb;
  ctx.fillRect(0, 0, w, h);

  ctx.strokeStyle = COLORS.gridMinor;
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let x = 0; x <= w; x += minor) {
    ctx.moveTo(x + 0.5, 0);
    ctx.lineTo(x + 0.5, h);
  }
  for (let y = 0; y <= h; y += minor) {
    ctx.moveTo(0, y + 0.5);
    ctx.lineTo(w, y + 0.5);
  }
  ctx.stroke();

  ctx.strokeStyle = COLORS.gridMajor;
  ctx.beginPath();
  for (let x = 0; x <= w; x += major) {
    ctx.moveTo(x + 0.5, 0);
    ctx.lineTo(x + 0.5, h);
  }
  for (let y = 0; y <= h; y += major) {
    ctx.moveTo(0, y + 0.5);
    ctx.lineTo(w, y + 0.5);
  }
  ctx.stroke();
}

function drawSolderPad(x, y, color) {
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x, y, 4.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = COLORS.pcb;
  ctx.beginPath();
  ctx.arc(x, y, 1.8, 0, Math.PI * 2);
  ctx.fill();
}

function draw() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(320, cv.clientWidth);
  const h = Math.max(340, cv.clientHeight);
  cv.width = Math.round(w * dpr);
  cv.height = Math.round(h * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const res = circuit.simulate(48);
  statusEl.textContent = res.settled
    ? `Settled (${res.deltas} deltas)`
    : `OSCILLATION (${res.oscillatingNodes.join(",")})`;
  statusEl.className = "badge " + (res.settled ? "ok" : "err");

  drawGrid(w, h);

  // Compute responsive viewport transform so schematics stay centered on mobile & desktop
  const logicalW = 580;
  const logicalH = 340;
  const scale = Math.min(w / logicalW, h / logicalH, 1.35);
  const offsetX = (w - logicalW * scale) / 2;
  const offsetY = (h - logicalH * scale) / 2;

  ctx.save();
  ctx.translate(offsetX, offsetY);
  ctx.scale(scale, scale);

  // Subtle corner silkscreen crop marks
  ctx.strokeStyle = "rgba(242, 239, 233, 0.22)";
  ctx.lineWidth = 1.2;
  ctx.strokeRect(22, 28, logicalW - 44, logicalH - 56);
  ctx.fillStyle = "rgba(242, 239, 233, 0.45)";
  ctx.font = '600 10px "IBM Plex Mono", ui-monospace, monospace';
  ctx.textAlign = "left";
  ctx.fillText("PCB-3C9 // LOGIC BENCH", 32, 46);

  // Orthogonal copper traces
  for (const wire of circuit.wires) {
    const a = circuit.nodes.get(wire.from);
    const b = circuit.nodes.get(wire.to);
    const traceColor =
      a.value === 1 ? COLORS.high : a.value === 0 ? COLORS.low : COLORS.unknown;

    const sx = a.x + 42;
    const sy = a.y;
    const ex = b.x - 42;
    const ey = b.y + (wire.pin === 1 ? 8 : wire.pin === 0 && b.type !== "NOT" && b.type !== "OUTPUT" ? -8 : 0);

    ctx.strokeStyle = traceColor;
    ctx.lineWidth = 2.8;
    ctx.lineJoin = "round";
    ctx.beginPath();
    ctx.moveTo(sx, sy);

    if (ex < sx) {
      // Feedback loop trace routed cleanly underneath
      const railY = Math.max(a.y, b.y) + 64;
      ctx.lineTo(sx + 18, sy);
      ctx.lineTo(sx + 18, railY);
      ctx.lineTo(ex - 18, railY);
      ctx.lineTo(ex - 18, ey);
      ctx.lineTo(ex, ey);
    } else {
      const midX = sx + (ex - sx) * 0.5 + (wire.pin === 1 ? 10 : -10);
      ctx.lineTo(midX, sy);
      ctx.lineTo(midX, ey);
      ctx.lineTo(ex, ey);
    }
    ctx.stroke();

    drawSolderPad(sx, sy, COLORS.copper);
    drawSolderPad(ex, ey, COLORS.copper);
  }

  // IC package nodes with silkscreen borders
  for (const n of circuit.nodes.values()) {
    const osc = res.oscillatingNodes.includes(n.id);
    const nw = 84;
    const nh = 46;
    const nx = n.x - nw / 2;
    const ny = n.y - nh / 2;

    ctx.fillStyle = osc ? COLORS.faultBg : COLORS.icBody;
    ctx.strokeStyle = osc
      ? COLORS.fault
      : n.value === 1
      ? COLORS.high
      : n.value === "X"
      ? COLORS.unknown
      : COLORS.silkMuted;
    ctx.lineWidth = 2;
    ctx.fillRect(nx, ny, nw, nh);
    ctx.strokeRect(nx, ny, nw, nh);

    // Pin-1 silkscreen notch
    ctx.fillStyle = COLORS.copper;
    ctx.beginPath();
    ctx.arc(nx + 7, ny + 7, 2.2, 0, Math.PI * 2);
    ctx.fill();

    // Text labels
    ctx.fillStyle = COLORS.silk;
    ctx.font = '700 11px "IBM Plex Mono", ui-monospace, monospace';
    ctx.textAlign = "center";
    ctx.fillText(`${n.id}:${n.type}`, n.x, n.y - 4);

    ctx.fillStyle =
      n.value === 1 ? COLORS.high : n.value === "X" ? COLORS.unknown : COLORS.silkMuted;
    ctx.font = '600 12px "IBM Plex Mono", ui-monospace, monospace';
    ctx.fillText(`[${n.value}]`, n.x, n.y + 14);
  }

  ctx.restore();
}

document.getElementById("puzzleList").innerHTML = LogicEngine.PUZZLES.map(
  (p) => `<li>${p.title}</li>`
).join("");

let currentPreset = "half_adder";
const toggleABtn = document.getElementById("toggleA");
const toggleBBtn = document.getElementById("toggleB");
const verifyBtn = document.getElementById("verifyBtn");

function syncPresetControls() {
  const isOsc = currentPreset === "oscillator";
  toggleABtn.disabled = isOsc;
  toggleBBtn.disabled = isOsc;
  verifyBtn.disabled = isOsc;
}

document.getElementById("preset").onchange = (e) => {
  currentPreset = e.target.value;
  currentPreset === "oscillator" ? buildOscillator() : buildHalfAdder();
  syncPresetControls();
  draw();
};

toggleABtn.onclick = () => {
  const n = circuit.nodes.get("A");
  if (n) {
    circuit.setInput("A", n.value ? 0 : 1);
    draw();
  }
};

toggleBBtn.onclick = () => {
  const n = circuit.nodes.get("B");
  if (n) {
    circuit.setInput("B", n.value ? 0 : 1);
    draw();
  }
};

verifyBtn.onclick = () => {
  if (currentPreset === "oscillator") {
    logEl.textContent = JSON.stringify(
      { ok: false, reason: "Truth-table verification applies to combinational Half-Adder preset; Ring Oscillator is a cyclic feedback circuit." },
      null,
      2
    );
    return;
  }
  const p = LogicEngine.PUZZLES[3];
  const r = circuit.verifyTruthTable(p.inputs, p.outputs, p.fn);
  logEl.textContent = JSON.stringify(r, null, 2);
  draw();
};

window.addEventListener("resize", draw);
buildHalfAdder();
syncPresetControls();
draw();
