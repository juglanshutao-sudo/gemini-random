const PRESETS = {
  classic: { a: -1.4, b: 1.6, c: 1.0, d: 0.7 },
  indigo: { a: -1.7, b: 1.3, c: -0.1, d: -1.2 },
  ribbon: { a: 1.5, b: -1.8, c: 1.6, d: 0.9 },
  lattice: { a: -1.8, b: -2.0, c: -0.5, d: -0.9 },
};

function syncHiDPI(canvas, w, h) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return ctx;
}

function renderCliffordPrint(canvas, params = PRESETS.classic) {
  const size = 512;
  const ctx = syncHiDPI(canvas, size, size);
  const { a, b, c, d } = params;

  const density = new Float32Array(size * size);
  let x = 0.1;
  let y = 0.1;
  const iterations = 60000;
  let maxLog = 0;

  for (let i = 0; i < iterations; i++) {
    const nx = Math.sin(a * y) + c * Math.cos(a * x);
    const ny = Math.sin(b * x) + d * Math.cos(b * y);
    x = nx;
    y = ny;
    const px = Math.floor(size / 2 + x * 96);
    const py = Math.floor(size / 2 + y * 96);
    if (px >= 0 && px < size && py >= 0 && py < size) {
      const idx = py * size + px;
      density[idx] += 1;
      const lv = Math.log1p(density[idx]);
      if (lv > maxLog) maxLog = lv;
    }
  }

  const img = ctx.createImageData(size, size);
  const data = img.data;
  const baseR = 245, baseG = 241, baseB = 232;
  const indR = 30, indG = 58, indB = 95;
  const sumiR = 26, sumiG = 29, sumiB = 36;
  const invMax = maxLog > 0 ? 1 / maxLog : 1;

  for (let i = 0; i < size * size; i++) {
    const count = density[i];
    const p = i * 4;
    if (count === 0) {
      data[p] = baseR;
      data[p + 1] = baseG;
      data[p + 2] = baseB;
      data[p + 3] = 255;
      continue;
    }
    const t = Math.min(1, Math.pow(Math.log1p(count) * invMax, 0.72) * 1.15);
    const r = t < 0.72
      ? baseR + (indR - baseR) * (t / 0.72)
      : indR + (sumiR - indR) * ((t - 0.72) / 0.28);
    const g = t < 0.72
      ? baseG + (indG - baseG) * (t / 0.72)
      : indG + (sumiG - indG) * ((t - 0.72) / 0.28);
    const bCh = t < 0.72
      ? baseB + (indB - baseB) * (t / 0.72)
      : indB + (sumiB - indB) * ((t - 0.72) / 0.28);
    data[p] = Math.round(r);
    data[p + 1] = Math.round(g);
    data[p + 2] = Math.round(bCh);
    data[p + 3] = 255;
  }

  const off = document.createElement("canvas");
  off.width = size;
  off.height = size;
  off.getContext("2d").putImageData(img, 0, 0);

  ctx.fillStyle = "#F5F1E8";
  ctx.fillRect(0, 0, size, size);
  ctx.drawImage(off, 0, 0, size, size);

  ctx.strokeStyle = "rgba(30, 58, 95, 0.16)";
  ctx.lineWidth = 1;
  ctx.strokeRect(10.5, 10.5, size - 21, size - 21);
}

if (typeof document !== "undefined") {
  const cv = document.getElementById("cv");
  const inputs = {
    a: document.getElementById("paramA"),
    b: document.getElementById("paramB"),
    c: document.getElementById("paramC"),
    d: document.getElementById("paramD"),
  };
  const outputs = {
    a: document.getElementById("valA"),
    b: document.getElementById("valB"),
    c: document.getElementById("valC"),
    d: document.getElementById("valD"),
  };
  const readout = document.getElementById("paramReadout");
  const presetBtns = Array.from(document.querySelectorAll(".preset-btn"));

  function currentParams() {
    return {
      a: parseFloat(inputs.a.value),
      b: parseFloat(inputs.b.value),
      c: parseFloat(inputs.c.value),
      d: parseFloat(inputs.d.value),
    };
  }

  function updateDisplayAndRender() {
    const p = currentParams();
    outputs.a.textContent = p.a.toFixed(2);
    outputs.b.textContent = p.b.toFixed(2);
    outputs.c.textContent = p.c.toFixed(2);
    outputs.d.textContent = p.d.toFixed(2);
    if (readout) {
      readout.textContent = `a = ${p.a.toFixed(2)} · b = ${p.b.toFixed(2)} · c = ${p.c.toFixed(2)} · d = ${p.d.toFixed(2)}`;
    }
    if (cv) renderCliffordPrint(cv, p);
  }

  function applyPreset(key) {
    const p = PRESETS[key] || PRESETS.classic;
    inputs.a.value = String(p.a);
    inputs.b.value = String(p.b);
    inputs.c.value = String(p.c);
    inputs.d.value = String(p.d);
    presetBtns.forEach((btn) => btn.classList.toggle("is-active", btn.dataset.preset === key));
    updateDisplayAndRender();
  }

  presetBtns.forEach((btn) => {
    btn.addEventListener("click", () => applyPreset(btn.dataset.preset));
  });

  Object.values(inputs).forEach((el) => {
    el.addEventListener("input", () => {
      presetBtns.forEach((btn) => btn.classList.remove("is-active"));
      updateDisplayAndRender();
    });
  });

  const btn = document.getElementById("rerenderBtn");
  if (btn) {
    btn.addEventListener("click", () => applyPreset("classic"));
  }

  updateDisplayAndRender();
}
