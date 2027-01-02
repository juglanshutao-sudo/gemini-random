const W = 120;
const H = 90;
// 0=Empty, 1=Sand, 2=Water, 3=Stone, 4=Wood, 5=Fire, 6=Steam
const COLORS = [
  "#0E0C0A",
  "#E2B76B",
  "#3B82F6",
  "#78716C",
  "#9A5B32",
  "#EF4444",
  "#CBD5E1",
];

let grid = new Uint8Array(W * H);
let brush = 1;
let brushRadius = 2;
let drawing = false;
let running = true;
let rafId = null;
let lastTick = 0;

const canvas = typeof document !== "undefined" ? document.getElementById("c") : null;
const ctx = canvas ? canvas.getContext("2d") : null;
const activeCountEl = typeof document !== "undefined" ? document.getElementById("activeCount") : null;
const steamCountEl = typeof document !== "undefined" ? document.getElementById("steamCount") : null;
const toggleSimBtn = typeof document !== "undefined" ? document.getElementById("toggleSim") : null;
const brushSizeEl = typeof document !== "undefined" ? document.getElementById("brushSize") : null;
const brushValEl = typeof document !== "undefined" ? document.getElementById("brushVal") : null;

function step() {
  // Bottom-up pass for falling solids & liquids
  for (let r = H - 2; r >= 0; r--) {
    const leftToRight = (r % 2 === 0);
    for (let k = 0; k < W; k++) {
      const c = leftToRight ? k : W - 1 - k;
      const i = r * W + c;
      const v = grid[i];

      if (v === 1) {
        // Sand falls and sinks through water
        if (grid[i + W] === 0 || grid[i + W] === 2) {
          const t = grid[i + W];
          grid[i + W] = 1;
          grid[i] = t;
        } else if (c > 0 && grid[i + W - 1] === 0) {
          grid[i + W - 1] = 1;
          grid[i] = 0;
        } else if (c + 1 < W && grid[i + W + 1] === 0) {
          grid[i + W + 1] = 1;
          grid[i] = 0;
        }
      } else if (v === 2) {
        // Water falls and spreads laterally
        if (grid[i + W] === 0) {
          grid[i + W] = 2;
          grid[i] = 0;
        } else if (c > 0 && grid[i - 1] === 0 && Math.random() < 0.5) {
          grid[i - 1] = 2;
          grid[i] = 0;
        } else if (c + 1 < W && grid[i + 1] === 0) {
          grid[i + 1] = 2;
          grid[i] = 0;
        }
      } else if (v === 5) {
        // Fire reacts with water -> steam, ignites adjacent wood
        if (r > 0 && grid[i - W] === 2) {
          grid[i - W] = 6;
          grid[i] = 0;
        } else if (c > 0 && grid[i - 1] === 2) {
          grid[i - 1] = 6;
          grid[i] = 0;
        } else if (c + 1 < W && grid[i + 1] === 2) {
          grid[i + 1] = 6;
          grid[i] = 0;
        } else if (grid[i + W] === 2) {
          grid[i + W] = 6;
          grid[i] = 0;
        } else {
          const dirs = [-W, W, -1, 1];
          for (let d = 0; d < dirs.length; d++) {
            const ni = i + dirs[d];
            if (ni >= 0 && ni < W * H && grid[ni] === 4 && Math.random() < 0.08) {
              grid[ni] = 5;
            }
          }
          if (Math.random() < 0.06) {
            grid[i] = 0;
          } else if (r > 0 && grid[i - W] === 0 && Math.random() < 0.4) {
            grid[i - W] = 5;
            grid[i] = 0;
          }
        }
      }
    }
  }

  // Top-down pass for rising steam
  for (let r = 1; r < H; r++) {
    for (let c = 0; c < W; c++) {
      const i = r * W + c;
      if (grid[i] === 6) {
        if (Math.random() < 0.03) {
          grid[i] = 0;
        } else if (grid[i - W] === 0) {
          grid[i - W] = 6;
          grid[i] = 0;
        } else if (c > 0 && grid[i - 1] === 0 && Math.random() < 0.5) {
          grid[i - 1] = 6;
          grid[i] = 0;
        } else if (c + 1 < W && grid[i + 1] === 0) {
          grid[i + 1] = 6;
          grid[i] = 0;
        }
      }
    }
  }
}

function render() {
  if (!ctx || !canvas) return;
  const sx = canvas.width / W;
  const sy = canvas.height / H;
  let active = 0;
  let steam = 0;

  ctx.fillStyle = COLORS[0];
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  for (let r = 0; r < H; r++) {
    for (let c = 0; c < W; c++) {
      const v = grid[r * W + c];
      if (v === 0) continue;
      active++;
      if (v === 6) steam++;
      ctx.fillStyle = COLORS[v] || COLORS[0];
      ctx.fillRect(c * sx, r * sy, sx + 0.5, sy + 0.5);
    }
  }

  if (activeCountEl) activeCountEl.textContent = String(active);
  if (steamCountEl) steamCountEl.textContent = String(steam);
}

function seedBasin() {
  grid.fill(0);
  // Stone apothecary basin
  for (let c = 26; c <= 94; c++) {
    grid[76 * W + c] = 3;
    grid[77 * W + c] = 3;
  }
  for (let r = 52; r <= 76; r++) {
    grid[r * W + 26] = 3;
    grid[r * W + 27] = 3;
    grid[r * W + 93] = 3;
    grid[r * W + 94] = 3;
  }
  // Wooden shelf
  for (let c = 38; c <= 62; c++) {
    grid[38 * W + c] = 4;
    grid[39 * W + c] = 4;
  }
  // Water pool
  for (let r = 64; r < 76; r++) {
    for (let c = 29; c <= 91; c++) {
      grid[r * W + c] = 2;
    }
  }
  // Sand dune falling from upper left
  for (let r = 18; r < 34; r++) {
    for (let c = 42; c <= 58; c++) {
      if (Math.random() < 0.72) grid[r * W + c] = 1;
    }
  }
  render();
}

function paintAtPointer(e) {
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  const cx = Math.floor(((e.clientX - rect.left) / rect.width) * W);
  const cy = Math.floor(((e.clientY - rect.top) / rect.height) * H);
  const rad = brushRadius;
  for (let dr = -rad; dr <= rad; dr++) {
    for (let dc = -rad; dc <= rad; dc++) {
      if (dr * dr + dc * dc > rad * rad + 1) continue;
      const nr = cy + dr;
      const nc = cx + dc;
      if (nr >= 0 && nr < H && nc >= 0 && nc < W) {
        grid[nr * W + nc] = brush;
      }
    }
  }
}

function setMaterial(matId) {
  brush = matId;
  if (typeof document === "undefined") return;
  document.querySelectorAll(".swatch-btn").forEach((btn) => {
    const active = parseInt(btn.dataset.mat, 10) === matId;
    btn.classList.toggle("is-selected", active);
    btn.setAttribute("aria-pressed", String(active));
  });
}

function stopLoop() {
  if (rafId !== null) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
}

function loop(ts) {
  if (!running) {
    rafId = null;
    return;
  }
  if (ts - lastTick >= 33) {
    step();
    render();
    lastTick = ts;
  }
  rafId = requestAnimationFrame(loop);
}

function toggleSimulation() {
  running = !running;
  if (toggleSimBtn) {
    toggleSimBtn.textContent = running ? "Pause" : "Resume";
    toggleSimBtn.setAttribute("aria-pressed", String(!running));
  }
  if (running) {
    stopLoop();
    lastTick = performance.now();
    rafId = requestAnimationFrame(loop);
  } else {
    stopLoop();
    render();
  }
}

if (canvas) {
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reducedMotion) {
    running = false;
    if (toggleSimBtn) {
      toggleSimBtn.textContent = "Resume";
      toggleSimBtn.setAttribute("aria-pressed", "true");
    }
  }

  canvas.addEventListener("pointerdown", (e) => {
    drawing = true;
    canvas.setPointerCapture(e.pointerId);
    paintAtPointer(e);
    render();
  });

  canvas.addEventListener("pointermove", (e) => {
    if (!drawing) return;
    paintAtPointer(e);
    render();
  });

  const endDraw = () => { drawing = false; };
  canvas.addEventListener("pointerup", endDraw);
  canvas.addEventListener("pointercancel", endDraw);

  document.querySelectorAll(".swatch-btn").forEach((btn) => {
    btn.addEventListener("click", () => setMaterial(parseInt(btn.dataset.mat, 10)));
  });

  if (brushSizeEl && brushValEl) {
    brushSizeEl.addEventListener("input", () => {
      brushRadius = parseInt(brushSizeEl.value, 10);
      brushValEl.textContent = String(brushRadius);
    });
  }

  if (toggleSimBtn) toggleSimBtn.addEventListener("click", toggleSimulation);

  const seedBtn = document.getElementById("seedBtn");
  if (seedBtn) seedBtn.addEventListener("click", seedBasin);

  const clearBtn = document.getElementById("clearBtn");
  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      grid.fill(0);
      render();
    });
  }

  window.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT") return;
    if (e.key >= "0" && e.key <= "5") {
      setMaterial(parseInt(e.key, 10));
    } else if (e.code === "Space") {
      e.preventDefault();
      toggleSimulation();
    } else if (e.key === "c" || e.key === "C") {
      grid.fill(0);
      render();
    }
  });

  seedBasin();
  if (running) {
    lastTick = performance.now();
    rafId = requestAnimationFrame(loop);
  }
}
