(function () {
  "use strict";

  const N = 8;
  // 0 empty, 1 red man (up), 2 red king, -1 ai man (down), -2 ai king
  let board = [];
  let selected = null;
  let mustContinueFrom = null;
  let winner = 0;
  let aiBusy = false;
  let btns = [];

  const gridEl = document.getElementById("dr-grid");
  const turnBadge = document.getElementById("turn-badge");
  const cRed = document.getElementById("c-red");
  const cAi = document.getElementById("c-ai");

  const cloneB = (b) => b.map(r => r.slice());
  const inB = (r, c) => r >= 0 && r < N && c >= 0 && c < N;

  function dirsFor(piece) {
    if (piece === 1) return [[-1, -1], [-1, 1]];
    if (piece === -1) return [[1, -1], [1, 1]];
    return [[-1, -1], [-1, 1], [1, -1], [1, 1]];
  }

  function legalMoves(b, side) {
    const jumps = [], slides = [];
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const p = b[r][c];
        if (Math.sign(p) !== side) continue;
        for (const [dr, dc] of dirsFor(p)) {
          const mr = r + dr, mc = c + dc;
          const jr = r + 2 * dr, jc = c + 2 * dc;
          if (inB(jr, jc) && Math.sign(b[mr][mc]) === -side && b[jr][jc] === 0) {
            jumps.push({ r, c, nr: jr, nc: jc, cap: [mr, mc] });
          } else if (inB(mr, mc) && b[mr][mc] === 0) {
            slides.push({ r, c, nr: mr, nc: mc, cap: null });
          }
        }
      }
    }
    return jumps.length ? jumps : slides;
  }

  function applyMove(b, mv) {
    const nb = cloneB(b);
    let p = nb[mv.r][mv.c];
    nb[mv.r][mv.c] = 0;
    if (mv.cap) nb[mv.cap[0]][mv.cap[1]] = 0;
    if (p === 1 && mv.nr === 0) p = 2;
    if (p === -1 && mv.nr === N - 1) p = -2;
    nb[mv.nr][mv.nc] = p;
    return nb;
  }

  function evalBoard(b) {
    let s = 0;
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const p = b[r][c];
        if (p === -1) s += 10 + r * 0.4;
        else if (p === -2) s += 18;
        else if (p === 1) s -= 10 + (N - 1 - r) * 0.4;
        else if (p === 2) s -= 18;
      }
    }
    return s;
  }

  function minimax(b, depth, alpha, beta, maxing) {
    const moves = legalMoves(b, maxing ? -1 : 1);
    if (depth === 0 || !moves.length) {
      return { score: !moves.length ? (maxing ? -500 : 500) : evalBoard(b), move: null };
    }
    let bestMv = moves[0];
    if (maxing) {
      let best = -1e9;
      for (const mv of moves) {
        const sc = minimax(applyMove(b, mv), depth - 1, alpha, beta, false).score;
        if (sc > best) { best = sc; bestMv = mv; }
        alpha = Math.max(alpha, best);
        if (beta <= alpha) break;
      }
      return { score: best, move: bestMv };
    } else {
      let best = 1e9;
      for (const mv of moves) {
        const sc = minimax(applyMove(b, mv), depth - 1, alpha, beta, true).score;
        if (sc < best) { best = sc; bestMv = mv; }
        beta = Math.min(beta, best);
        if (beta <= alpha) break;
      }
      return { score: best, move: bestMv };
    }
  }

  function buildBoard() {
    gridEl.innerHTML = "";
    btns = [];
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "sq " + ((r + c) % 2 === 0 ? "light" : "dark");
        btn.setAttribute("aria-label", `Row ${N - r}, Column ${String.fromCharCode(65 + c)}`);
        btn.addEventListener("click", () => onClick(r, c));
        gridEl.appendChild(btn);
        btns.push(btn);
      }
    }
  }

  function activeRedMoves() {
    const all = legalMoves(board, 1);
    if (mustContinueFrom) {
      return all.filter(m => m.cap && m.r === mustContinueFrom[0] && m.c === mustContinueFrom[1]);
    }
    return all;
  }

  function render() {
    const allRed = activeRedMoves();
    const dstSet = new Set();
    if (selected) {
      allRed.filter(m => m.r === selected[0] && m.c === selected[1]).forEach(m => dstSet.add(m.nr * N + m.nc));
    }
    let rCnt = 0, aCnt = 0;
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const p = board[r][c];
        if (p > 0) rCnt++;
        else if (p < 0) aCnt++;
        const btn = btns[r * N + c];
        if (p > 0) btn.innerHTML = `<span class="disc disc-r">${p === 2 ? "K" : ""}</span>`;
        else if (p < 0) btn.innerHTML = `<span class="disc disc-b">${p === -2 ? "K" : ""}</span>`;
        else btn.innerHTML = "";
        const pieceDesc = p === 1 ? "Red man" : (p === 2 ? "Red king" : (p === -1 ? "Ivory AI man" : (p === -2 ? "Ivory AI king" : "empty")));
        btn.setAttribute("aria-label", `Row ${N - r}, Column ${String.fromCharCode(65 + c)}, ${pieceDesc}`);
        btn.classList.toggle("is-sel", Boolean(selected && selected[0] === r && selected[1] === c));
        btn.classList.toggle("is-dst", dstSet.has(r * N + c));
      }
    }
    cRed.textContent = String(rCnt);
    cAi.textContent = String(aCnt);
    if (winner === 1) turnBadge.textContent = "Red Wins!";
    else if (winner === -1) turnBadge.textContent = "Ivory AI Wins";
    else if (aiBusy) turnBadge.textContent = "AI Thinking...";
    else if (mustContinueFrom) turnBadge.textContent = "Red to Move (Continue Multi-Jump)";
    else turnBadge.textContent = allRed.some(m => m.cap) ? "Red to Move (Forced Capture)" : "Red to Move";
  }

  function onClick(r, c) {
    if (winner || aiBusy) return;
    const moves = activeRedMoves();
    if (board[r][c] > 0) {
      if (!mustContinueFrom && moves.some(m => m.r === r && m.c === c)) {
        selected = [r, c];
        render();
      }
      return;
    }
    if (selected) {
      const mv = moves.find(m => m.r === selected[0] && m.c === selected[1] && m.nr === r && m.nc === c);
      if (mv) {
        const wasMan = board[mv.r][mv.c] === 1;
        board = applyMove(board, mv);
        const promoted = wasMan && board[mv.nr][mv.nc] === 2;
        if (mv.cap && !promoted) {
          const nextJumps = legalMoves(board, 1).filter(m => m.cap && m.r === mv.nr && m.c === mv.nc);
          if (nextJumps.length > 0) {
            mustContinueFrom = [mv.nr, mv.nc];
            selected = [mv.nr, mv.nc];
            render();
            return;
          }
        }
        mustContinueFrom = null;
        selected = null;
        if (!legalMoves(board, -1).length) { winner = 1; render(); return; }
        aiBusy = true;
        render();
        setTimeout(() => {
          const { move } = minimax(board, 3, -1e9, 1e9, true);
          if (move) {
            let curMv = move;
            let aiWasMan = board[curMv.r][curMv.c] === -1;
            board = applyMove(board, curMv);
            let aiProm = aiWasMan && board[curMv.nr][curMv.nc] === -2;
            while (curMv.cap && !aiProm) {
              const chain = legalMoves(board, -1).filter(m => m.cap && m.r === curMv.nr && m.c === curMv.nc);
              if (!chain.length) break;
              curMv = chain[0];
              aiWasMan = board[curMv.r][curMv.c] === -1;
              board = applyMove(board, curMv);
              aiProm = aiWasMan && board[curMv.nr][curMv.nc] === -2;
            }
          }
          if (!legalMoves(board, 1).length) winner = -1;
          aiBusy = false;
          render();
        }, 180);
      }
    }
  }

  function reset() {
    board = Array.from({ length: N }, (_, r) =>
      Array.from({ length: N }, (_, c) => {
        if ((r + c) % 2 === 0) return 0;
        if (r < 3) return -1;
        if (r >= 5) return 1;
        return 0;
      })
    );
    selected = null;
    mustContinueFrom = null;
    winner = 0;
    aiBusy = false;
    render();
  }

  document.getElementById("btn-new").addEventListener("click", reset);
  buildBoard();
  reset();
})();
