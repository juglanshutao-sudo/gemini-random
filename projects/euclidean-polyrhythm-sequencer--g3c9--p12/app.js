const tracks = [
  { name: "Kick", k: 3, n: 8, r: 0, color: "#EA580C", freq: 110, step: 0, muted: false },
  { name: "Snare", k: 5, n: 12, r: 2, color: "#E5A93C", freq: 240, step: 0, muted: false },
  { name: "Hat", k: 7, n: 16, r: 0, color: "#14B8A6", freq: 920, step: 0, muted: false },
];

const PRESETS = {
  default: [
    { k: 3, n: 8, r: 0 },
    { k: 5, n: 12, r: 2 },
    { k: 7, n: 16, r: 0 },
  ],
  tresillo: [
    { k: 3, n: 8, r: 0 },
    { k: 4, n: 8, r: 1 },
    { k: 5, n: 8, r: 0 },
  ],
  bossa: [
    { k: 5, n: 16, r: 0 },
    { k: 3, n: 8, r: 1 },
    { k: 9, n: 16, r: 0 },
  ],
  afro: [
    { k: 5, n: 12, r: 0 },
    { k: 7, n: 12, r: 0 },
    { k: 4, n: 12, r: 1 },
  ],
};

const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const playBtn = document.getElementById("playBtn");
const bpmEl = document.getElementById("bpm");
const bpmVal = document.getElementById("bpmVal");
const cycleInfo = document.getElementById("cycleInfo");
const trackControlsEl = document.getElementById("trackControls");

const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let actx = null;
let playing = false;
let timer = null;
let nextTime = 0;
let globalStep = 0;
let rafId = null;

function recomputePatterns() {
  tracks.forEach((t) => {
    if (t.k > t.n) t.k = t.n;
    t.r = ((t.r % t.n) + t.n) % t.n;
    t.pat = Bjorklund.bjorklund(t.k, t.n, t.r);
    t.step = globalStep % t.n;
  });
  const lcm = Bjorklund.polyrhythmCycle(tracks.map((t) => t.n));
  cycleInfo.textContent = `LCM Cycle: ${lcm} steps`;
}

function buildTrackControls() {
  trackControlsEl.innerHTML = "";
  tracks.forEach((t, ti) => {
    const card = document.createElement("div");
    card.className = `track-card${t.muted ? " is-muted" : ""}`;
    card.dataset.track = String(ti);

    const top = document.createElement("div");
    top.className = "track-top";

    const nameGroup = document.createElement("div");
    nameGroup.className = "track-name-group";
    const dot = document.createElement("span");
    dot.className = "track-dot";
    dot.style.backgroundColor = t.color;
    const title = document.createElement("span");
    title.className = "track-name";
    title.textContent = t.name;
    const ratio = document.createElement("span");
    ratio.className = "track-ratio";
    ratio.id = `ratio-${ti}`;
    ratio.textContent = `E(${t.k},${t.n})`;
    nameGroup.append(dot, title, ratio);

    const muteBtn = document.createElement("button");
    muteBtn.type = "button";
    muteBtn.className = `btn-mute${t.muted ? " is-muted" : ""}`;
    muteBtn.textContent = t.muted ? "Muted" : "Mute";
    muteBtn.setAttribute("aria-pressed", String(t.muted));
    muteBtn.addEventListener("click", () => {
      t.muted = !t.muted;
      card.classList.toggle("is-muted", t.muted);
      muteBtn.classList.toggle("is-muted", t.muted);
      muteBtn.textContent = t.muted ? "Muted" : "Mute";
      muteBtn.setAttribute("aria-pressed", String(t.muted));
      draw();
    });
    top.append(nameGroup, muteBtn);

    const sliders = document.createElement("div");
    sliders.className = "track-sliders";

    sliders.appendChild(makeSliderRow(`Pulses`, `k-${ti}`, 0, t.n, t.k, (val) => {
      t.k = val;
      recomputePatterns();
      updateTrackCard(ti);
      draw();
    }));

    sliders.appendChild(makeSliderRow(`Steps`, `n-${ti}`, 3, 24, t.n, (val) => {
      t.n = val;
      const kInput = document.getElementById(`k-${ti}`);
      if (kInput) kInput.max = String(val);
      if (t.k > val) t.k = val;
      const rInput = document.getElementById(`r-${ti}`);
      if (rInput) rInput.max = String(Math.max(0, val - 1));
      recomputePatterns();
      updateTrackCard(ti);
      draw();
    }));

    sliders.appendChild(makeSliderRow(`Rotate`, `r-${ti}`, 0, Math.max(0, t.n - 1), t.r, (val) => {
      t.r = val;
      recomputePatterns();
      updateTrackCard(ti);
      draw();
    }));

    const pipRow = document.createElement("div");
    pipRow.className = "track-pattern";
    pipRow.id = `pips-${ti}`;

    card.append(top, sliders, pipRow);
    trackControlsEl.appendChild(card);
    updateTrackCard(ti);
  });
}

function makeSliderRow(labelText, id, min, max, value, onChange) {
  const row = document.createElement("div");
  row.className = "mini-ctrl";
  const label = document.createElement("label");
  label.htmlFor = id;
  label.textContent = labelText;
  const input = document.createElement("input");
  input.type = "range";
  input.id = id;
  input.min = String(min);
  input.max = String(max);
  input.value = String(value);
  const out = document.createElement("output");
  out.htmlFor = id;
  out.className = "mini-val";
  out.id = `${id}-val`;
  out.textContent = String(value);
  input.addEventListener("input", () => {
    const val = parseInt(input.value, 10);
    out.textContent = String(val);
    onChange(val);
  });
  row.append(label, input, out);
  return row;
}

function updateTrackCard(ti) {
  const t = tracks[ti];
  const ratioEl = document.getElementById(`ratio-${ti}`);
  if (ratioEl) ratioEl.textContent = `E(${t.k},${t.n})`;
  const kEl = document.getElementById(`k-${ti}`);
  const kOut = document.getElementById(`k-${ti}-val`);
  const nEl = document.getElementById(`n-${ti}`);
  const nOut = document.getElementById(`n-${ti}-val`);
  const rEl = document.getElementById(`r-${ti}`);
  const rOut = document.getElementById(`r-${ti}-val`);
  if (kEl && kOut) { kEl.max = String(t.n); kEl.value = String(t.k); kOut.textContent = String(t.k); }
  if (nEl && nOut) { nEl.value = String(t.n); nOut.textContent = String(t.n); }
  if (rEl && rOut) { rEl.max = String(Math.max(0, t.n - 1)); rEl.value = String(t.r); rOut.textContent = String(t.r); }

  const pipRow = document.getElementById(`pips-${ti}`);
  if (!pipRow) return;
  pipRow.innerHTML = "";
  for (let i = 0; i < t.n; i++) {
    const pip = document.createElement("span");
    pip.className = "step-pip";
    if (t.pat[i]) {
      pip.classList.add("is-hit");
      pip.style.backgroundColor = t.color;
      pip.style.borderColor = t.color;
    }
    if (i === t.step) pip.classList.add("is-current");
    pipRow.appendChild(pip);
  }
}

function triggerDrum(freq, time) {
  if (!actx) return;
  const osc = actx.createOscillator();
  const g = actx.createGain();
  osc.frequency.setValueAtTime(freq, time);
  osc.frequency.exponentialRampToValueAtTime(Math.max(30, freq * 0.35), time + 0.09);
  g.gain.setValueAtTime(0.24, time);
  g.gain.exponentialRampToValueAtTime(0.001, time + 0.11);
  osc.connect(g);
  g.connect(actx.destination);
  osc.start(time);
  osc.stop(time + 0.12);
}

function scheduler() {
  if (!actx || !playing) return;
  const stepDur = 60 / parseInt(bpmEl.value, 10) / 4;
  while (nextTime < actx.currentTime + 0.1) {
    tracks.forEach((t, ti) => {
      const idx = globalStep % t.n;
      t.step = idx;
      if (!t.muted && t.pat[idx]) triggerDrum(t.freq, nextTime);
      updateTrackCard(ti);
    });
    nextTime += stepDur;
    globalStep++;
  }
}

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const rect = cv.getBoundingClientRect();
  const w = Math.max(240, Math.floor(rect.width));
  const h = Math.max(240, Math.floor(rect.height));
  cv.width = Math.floor(w * dpr);
  cv.height = Math.floor(h * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  draw();
}

function draw() {
  const rect = cv.getBoundingClientRect();
  const w = Math.max(240, rect.width);
  const h = Math.max(240, rect.height);
  const cx = w / 2;
  const cy = h / 2;
  const maxRad = Math.min(w, h) * 0.42;

  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = "#111316";
  ctx.fillRect(0, 0, w, h);

  // Radial bezel reference ticks
  ctx.strokeStyle = "rgba(166, 170, 181, 0.18)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(cx, cy, maxRad + 12, 0, Math.PI * 2);
  ctx.stroke();

  // Crosshair
  ctx.strokeStyle = "rgba(82, 89, 105, 0.25)";
  ctx.beginPath();
  ctx.moveTo(cx - maxRad - 12, cy);
  ctx.lineTo(cx + maxRad + 12, cy);
  ctx.moveTo(cx, cy - maxRad - 12);
  ctx.lineTo(cx, cy + maxRad + 12);
  ctx.stroke();

  // Track rings & Euclidean polygons
  const radii = [maxRad * 0.42, maxRad * 0.71, maxRad * 0.98];
  tracks.forEach((t, ti) => {
    const rad = radii[ti];
    ctx.globalAlpha = t.muted ? 0.3 : 1;

    ctx.strokeStyle = "#343944";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.arc(cx, cy, rad, 0, Math.PI * 2);
    ctx.stroke();

    const hits = [];
    for (let i = 0; i < t.n; i++) {
      const ang = (i / t.n) * Math.PI * 2 - Math.PI / 2;
      const x = cx + Math.cos(ang) * rad;
      const y = cy + Math.sin(ang) * rad;
      if (t.pat[i]) hits.push([x, y]);
    }

    if (hits.length > 1) {
      ctx.strokeStyle = t.color;
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      hits.forEach(([x, y], i) => {
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.stroke();
    }

    for (let i = 0; i < t.n; i++) {
      const ang = (i / t.n) * Math.PI * 2 - Math.PI / 2;
      const x = cx + Math.cos(ang) * rad;
      const y = cy + Math.sin(ang) * rad;
      const isCurrent = i === t.step;
      const isHit = Boolean(t.pat[i]);

      ctx.fillStyle = isCurrent ? "#14B8A6" : isHit ? t.color : "#4B5262";
      ctx.beginPath();
      ctx.arc(x, y, isCurrent ? 7 : isHit ? 5.5 : 2.8, 0, Math.PI * 2);
      ctx.fill();

      if (isCurrent && isHit && !reducedMotion) {
        ctx.strokeStyle = "#F4F1EA";
        ctx.lineWidth = 1.8;
        ctx.stroke();
      }
    }

    ctx.globalAlpha = 1;
  });

  // Sage-teal playhead needle for outer ring
  const needleAng = (tracks[0].step / tracks[0].n) * Math.PI * 2 - Math.PI / 2;
  ctx.strokeStyle = "rgba(20, 184, 166, 0.7)";
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.lineTo(cx + Math.cos(needleAng) * (maxRad + 10), cy + Math.sin(needleAng) * (maxRad + 10));
  ctx.stroke();

  // Center hub
  ctx.fillStyle = "#202329";
  ctx.beginPath();
  ctx.arc(cx, cy, 8, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = playing ? "#14B8A6" : "#525969";
  ctx.lineWidth = 2;
  ctx.stroke();
}

function stopLoop() {
  if (rafId !== null) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
}

function loop() {
  if (!playing) {
    rafId = null;
    return;
  }
  draw();
  rafId = requestAnimationFrame(loop);
}

function togglePlay() {
  if (!actx) {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (AudioCtx) actx = new AudioCtx();
  }
  if (actx && actx.state === "suspended") actx.resume();
  playing = !playing;
  playBtn.textContent = playing ? "Stop" : "Play";
  playBtn.classList.toggle("is-playing", playing);
  playBtn.setAttribute("aria-pressed", String(playing));

  if (playing) {
    nextTime = (actx ? actx.currentTime : 0) + 0.05;
    if (timer) clearInterval(timer);
    timer = setInterval(scheduler, 25);
    stopLoop();
    rafId = requestAnimationFrame(loop);
  } else {
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
    stopLoop();
    draw();
  }
}

bpmEl.addEventListener("input", () => {
  bpmVal.textContent = bpmEl.value;
});

playBtn.addEventListener("click", togglePlay);

document.querySelectorAll(".btn-preset").forEach((btn) => {
  btn.addEventListener("click", () => {
    const preset = PRESETS[btn.dataset.preset];
    if (!preset) return;
    preset.forEach((cfg, i) => {
      tracks[i].k = cfg.k;
      tracks[i].n = cfg.n;
      tracks[i].r = cfg.r;
    });
    recomputePatterns();
    tracks.forEach((_, i) => updateTrackCard(i));
    draw();
  });
});

window.addEventListener("keydown", (e) => {
  if (e.code === "Space" && e.target.tagName !== "INPUT" && e.target.tagName !== "BUTTON") {
    e.preventDefault();
    togglePlay();
  }
});

window.addEventListener("resize", resize);

recomputePatterns();
buildTrackControls();
resize();
