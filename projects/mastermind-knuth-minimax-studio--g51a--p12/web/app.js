// Mastermind Knuth 5-Guess Minimax Studio — Interactive Play + Exact 1296-Candidate Minimax Solver
const PEGS = [
  { id: 0, label: "1 Red", bg: "#c83232", ink: "#ffffff" },
  { id: 1, label: "2 Gold", bg: "#d99b26", ink: "#1b1817" },
  { id: 2, label: "3 Jade", bg: "#1f7a5a", ink: "#ffffff" },
  { id: 3, label: "4 Blue", bg: "#2563eb", ink: "#ffffff" },
  { id: 4, label: "5 Plum", bg: "#7e3af2", ink: "#ffffff" },
  { id: 5, label: "6 Ivory", bg: "#ebe3d5", ink: "#1b1817" }
];

const ALL_CODES = [];
for (let a = 0; a < 6; a++)
  for (let b = 0; b < 6; b++)
    for (let c = 0; c < 6; c++)
      for (let d = 0; d < 6; d++) ALL_CODES.push([a, b, c, d]);

function score(secret, guess) {
  let b = 0, w = 0;
  const sc = [0, 0, 0, 0, 0, 0], gc = [0, 0, 0, 0, 0, 0];
  for (let i = 0; i < 4; i++) {
    if (secret[i] === guess[i]) b++;
    else { sc[secret[i]]++; gc[guess[i]]++; }
  }
  for (let k = 0; k < 6; k++) w += Math.min(sc[k], gc[k]);
  return [b, w];
}

function knuthNextGuess(candidates, turnIndex) {
  if (turnIndex === 0) return [0, 0, 1, 1];
  if (candidates.length === 1) return candidates[0];
  const candSet = new Set(candidates.map(c => c.join(",")));
  let bestGuess = candidates[0], bestWorst = Infinity, bestInCand = false;
  // Evaluate full 1296 space for Knuth minimax
  for (const g of ALL_CODES) {
    const buckets = new Map();
    let worst = 0;
    for (const s of candidates) {
      const [b, w] = score(s, g);
      const key = b * 5 + w;
      const cnt = (buckets.get(key) || 0) + 1;
      buckets.set(key, cnt);
      if (cnt > worst) worst = cnt;
      if (worst > bestWorst) break;
    }
    const inCand = candSet.has(g.join(","));
    if (worst < bestWorst || (worst === bestWorst && inCand && !bestInCand)) {
      bestWorst = worst;
      bestGuess = g;
      bestInCand = inCand;
    }
  }
  return bestGuess;
}

let secret = [];
let candidates = [];
let history = [];
let current = [];
let revealed = false;
let solved = false;

function newGame() {
  secret = Array.from({ length: 4 }, () => Math.floor(Math.random() * 6));
  candidates = [...ALL_CODES];
  history = [];
  current = [];
  revealed = false;
  solved = false;
  document.getElementById("statusNote").textContent = "New 4-peg secret generated. Pick pegs or run Knuth Optimal Guess.";
  render();
}

function submitGuess(guess) {
  if (solved || history.length >= 10) return;
  const [b, w] = score(secret, guess);
  candidates = candidates.filter(c => {
    const [cb, cw] = score(c, guess);
    return cb === b && cw === w;
  });
  history.push({ guess: [...guess], b, w, remaining: candidates.length });
  current = [];
  if (b === 4) {
    solved = true;
    revealed = true;
    document.getElementById("statusNote").textContent = `Code cracked in ${history.length} guess${history.length === 1 ? "" : "es"}!`;
  } else if (history.length >= 10) {
    revealed = true;
    document.getElementById("statusNote").textContent = `Out of turns. Secret was ${secret.map(i => i + 1).join("-")}.`;
  } else {
    document.getElementById("statusNote").textContent = `Feedback: ${b} exact (red), ${w} color-only (white). ${candidates.length} candidates remain.`;
  }
  render();
}

function render() {
  const rowsEl = document.getElementById("rows");
  rowsEl.innerHTML = history.length
    ? history.map((h, i) => {
        const pegsHtml = h.guess.map(id => `<span class="peg" style="background:${PEGS[id].bg};color:${PEGS[id].ink}">${id + 1}</span>`).join("");
        const pins = [...Array(h.b).fill("exact"), ...Array(h.w).fill("white"), ...Array(4 - h.b - h.w).fill("")];
        const fbHtml = pins.map(cls => `<span class="pin ${cls}"></span>`).join("");
        return `<div class="guess-row"><span class="row-idx">#${i + 1}</span><div class="pegs">${pegsHtml}</div><span class="row-rem" title="Remaining consistent codes">${h.remaining} left</span><div class="feedback" aria-label="${h.b} exact, ${h.w} misplaced">${fbHtml}</div></div>`;
      }).join("")
    : `<div class="note" style="border:0;padding:12px 0;">No guesses submitted yet.</div>`;

  const slotsEl = document.getElementById("curSlots");
  slotsEl.innerHTML = Array.from({ length: 4 }, (_, i) => {
    if (i < current.length) {
      const p = PEGS[current[i]];
      return `<span class="peg" style="background:${p.bg};color:${p.ink}">${p.id + 1}</span>`;
    }
    return `<span class="peg empty">?</span>`;
  }).join("");

  document.getElementById("mTurn").textContent = `${history.length}/10`;
  document.getElementById("mCand").textContent = String(candidates.length);
  document.getElementById("mSecret").textContent = revealed ? secret.map(i => i + 1).join("-") : "Hidden";
  document.getElementById("btnBack").disabled = current.length === 0 || solved || history.length >= 10;
  document.getElementById("btnSubmit").disabled = current.length !== 4 || solved || history.length >= 10;
  document.getElementById("btnKnuthStep").disabled = solved || history.length >= 10;
  document.getElementById("btnKnuthAll").disabled = solved || history.length >= 10;
}

if (typeof document !== "undefined" && document.getElementById("pegPicker")) {
  const picker = document.getElementById("pegPicker");
  PEGS.forEach(p => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pick-btn";
    btn.style.background = p.bg;
    btn.style.color = p.ink;
    btn.textContent = p.label;
    btn.addEventListener("click", () => {
      if (solved || current.length >= 4) return;
      current.push(p.id);
      render();
    });
    picker.appendChild(btn);
  });

  document.getElementById("btnBack").addEventListener("click", () => { current.pop(); render(); });
  document.getElementById("btnSubmit").addEventListener("click", () => submitGuess(current));
  document.getElementById("btnKnuthStep").addEventListener("click", () => {
    const g = knuthNextGuess(candidates, history.length);
    submitGuess(g);
  });
  document.getElementById("btnKnuthAll").addEventListener("click", () => {
    while (!solved && history.length < 10) {
      const g = knuthNextGuess(candidates, history.length);
      submitGuess(g);
    }
  });
  document.getElementById("btnReveal").addEventListener("click", () => { revealed = true; render(); });
  document.getElementById("btnNew").addEventListener("click", newGame);
  window.addEventListener("keydown", e => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA" || e.target.tagName === "SELECT")) return;
    if (e.key >= "1" && e.key <= "6") {
      if (!solved && history.length < 10 && current.length < 4) {
        current.push(Number(e.key) - 1);
        render();
      }
    } else if (e.key === "Backspace") {
      if (!solved && current.length > 0) {
        e.preventDefault();
        current.pop();
        render();
      }
    } else if (e.key === "Enter" && current.length === 4 && !solved && history.length < 10) {
      e.preventDefault();
      submitGuess(current);
    }
  });
  newGame();
}
