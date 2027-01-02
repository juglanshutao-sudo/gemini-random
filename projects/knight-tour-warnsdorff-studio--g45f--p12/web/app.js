(function () {
  "use strict";

  const MOVES = [
    [-2, -1], [-2, 1], [-1, -2], [-1, 2],
    [1, -2], [1, 2], [2, -1], [2, 1]
  ];

  let N = 8;
  let startR = 0, startC = 0;
  let tour = [];
  let backtracks = 0;
  let stepLimit = 64;
  let animTimer = null;
  let cells = [];

  const gridEl = document.getElementById("chess-grid");
  const svgEl = document.getElementById("path-overlay");
  const sizeSel = document.getElementById("size-select");
  const sliderEl = document.getElementById("step-slider");
  const stepValEl = document.getElementById("step-val");
  const badgeEl = document.getElementById("tour-badge");
  const mStart = document.getElementById("m-start");
  const mVisited = document.getElementById("m-visited");
  const mClosed = document.getElementById("m-closed");
  const mBacktracks = document.getElementById("m-backtracks");
  const btnAnimate = document.getElementById("btn-animate");

  function coordLabel(r, c) {
    return String.fromCharCode(97 + c) + (N - r);
  }

  function isKnightJump(a, b) {
    const dr = Math.abs(a[0] - b[0]);
    const dc = Math.abs(a[1] - b[1]);
    return (dr === 2 && dc === 1) || (dr === 1 && dc === 2);
  }

  function solveWarnsdorff(n, sr, sc) {
    const visited = Array.from({ length: n }, () => new Uint8Array(n));
    const path = [[sr, sc]];
    visited[sr][sc] = 1;
    let bt = 0;
    const total = n * n;
    const center = (n - 1) / 2;

    function onwardDegree(r, c) {
      let deg = 0;
      for (let i = 0; i < 8; i++) {
        const nr = r + MOVES[i][0], nc = c + MOVES[i][1];
        if (nr >= 0 && nr < n && nc >= 0 && nc < n && !visited[nr][nc]) deg++;
      }
      return deg;
    }

    function dfs(r, c) {
      if (path.length === total) return true;
      const cands = [];
      for (let i = 0; i < 8; i++) {
        const nr = r + MOVES[i][0], nc = c + MOVES[i][1];
        if (nr >= 0 && nr < n && nc >= 0 && nc < n && !visited[nr][nc]) {
          const deg = onwardDegree(nr, nc);
          const dist = Math.hypot(nr - center, nc - center);
          cands.push({ nr, nc, deg, dist });
        }
      }
      cands.sort((a, b) => a.deg - b.deg || b.dist - a.dist);
      for (let i = 0; i < cands.length; i++) {
        const { nr, nc } = cands[i];
        visited[nr][nc] = 1;
        path.push([nr, nc]);
        if (dfs(nr, nc)) return true;
        path.pop();
        visited[nr][nc] = 0;
        bt++;
        if (bt > 40000) return false;
      }
      return false;
    }

    const ok = dfs(sr, sc);
    return { ok, path, backtracks: bt };
  }

  function stopAnim() {
    if (animTimer !== null) {
      clearInterval(animTimer);
      animTimer = null;
      btnAnimate.textContent = "Animate Tour";
    }
  }

  function buildBoard() {
    gridEl.innerHTML = "";
    gridEl.style.gridTemplateColumns = `repeat(${N}, 1fr)`;
    gridEl.style.gridTemplateRows = `repeat(${N}, 1fr)`;
    cells = [];
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "sq-btn " + ((r + c) % 2 === 0 ? "light" : "dark");
        btn.setAttribute("aria-label", `Square ${coordLabel(r, c)}`);
        const span = document.createElement("span");
        span.className = "sq-num";
        btn.appendChild(span);
        btn.addEventListener("click", () => {
          stopAnim();
          startR = r;
          startC = c;
          runTour();
        });
        gridEl.appendChild(btn);
        cells.push(btn);
      }
    }
  }

  function renderTour() {
    const shown = Math.min(stepLimit, tour.length);
    const orderMap = new Map();
    for (let i = 0; i < shown; i++) {
      orderMap.set(tour[i][0] * N + tour[i][1], i + 1);
    }

    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const idx = r * N + c;
        const btn = cells[idx];
        const span = btn.firstChild;
        const step = orderMap.get(idx);
        btn.classList.toggle("is-start", r === startR && c === startC);
        btn.classList.toggle("is-current", step === shown && shown > 0);
        if (step) {
          span.textContent = String(step);
          span.classList.add("visited");
        } else {
          span.textContent = "";
          span.classList.remove("visited");
        }
      }
    }

    svgEl.setAttribute("viewBox", `0 0 ${N * 100} ${N * 100}`);
    if (shown >= 2) {
      const pts = [];
      for (let i = 0; i < shown; i++) {
        pts.push(`${tour[i][1] * 100 + 50},${tour[i][0] * 100 + 50}`);
      }
      const isClosed = tour.length === N * N && shown === tour.length && isKnightJump(tour[0], tour[tour.length - 1]);
      let markup = `<polyline points="${pts.join(" ")}" fill="none" stroke="#8F2430" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" opacity="0.72"/>`;
      if (isClosed) {
        const a = tour[0], b = tour[tour.length - 1];
        markup += `<line x1="${b[1]*100+50}" y1="${b[0]*100+50}" x2="${a[1]*100+50}" y2="${a[0]*100+50}" stroke="#1E5B45" stroke-width="6" stroke-dasharray="14 10"/>`;
      }
      svgEl.innerHTML = markup;
    } else {
      svgEl.innerHTML = "";
    }

    stepValEl.textContent = `${shown} / ${tour.length || N * N}`;
  }

  function runTour() {
    const res = solveWarnsdorff(N, startR, startC);
    tour = res.path;
    backtracks = res.backtracks;
    stepLimit = tour.length;
    sliderEl.max = String(Math.max(1, tour.length));
    sliderEl.value = String(stepLimit);

    const closed = res.ok && tour.length === N * N && isKnightJump(tour[0], tour[tour.length - 1]);
    mStart.textContent = coordLabel(startR, startC);
    mVisited.textContent = `${tour.length} / ${N * N}`;
    mClosed.textContent = res.ok ? (closed ? "Closed Loop" : "Open Tour") : "Incomplete";
    mBacktracks.textContent = String(backtracks);

    badgeEl.textContent = res.ok ? (closed ? "Closed Hamiltonian Tour" : "Complete Open Tour") : "No Tour Found";
    badgeEl.classList.toggle("is-closed", closed);
    renderTour();
  }

  sizeSel.addEventListener("change", () => {
    stopAnim();
    N = parseInt(sizeSel.value, 10);
    startR = Math.min(startR, N - 1);
    startC = Math.min(startC, N - 1);
    buildBoard();
    runTour();
  });

  document.getElementById("btn-solve").addEventListener("click", () => {
    stopAnim();
    runTour();
  });

  document.getElementById("btn-random").addEventListener("click", () => {
    stopAnim();
    startR = Math.floor(Math.random() * N);
    startC = Math.floor(Math.random() * N);
    runTour();
  });

  sliderEl.addEventListener("input", () => {
    stopAnim();
    stepLimit = parseInt(sliderEl.value, 10);
    renderTour();
  });

  btnAnimate.addEventListener("click", () => {
    if (animTimer !== null) {
      stopAnim();
      return;
    }
    if (!tour.length) runTour();
    stepLimit = 1;
    sliderEl.value = "1";
    renderTour();
    btnAnimate.textContent = "Pause";
    animTimer = setInterval(() => {
      if (stepLimit >= tour.length) {
        stopAnim();
        return;
      }
      stepLimit++;
      sliderEl.value = String(stepLimit);
      renderTour();
    }, 110);
  });

  document.getElementById("btn-clear").addEventListener("click", () => {
    stopAnim();
    stepLimit = 1;
    sliderEl.value = "1";
    renderTour();
  });

  buildBoard();
  runTour();
})();
