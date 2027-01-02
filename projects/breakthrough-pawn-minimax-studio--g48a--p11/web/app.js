(function () {
  "use strict";

  const N = 8;
  let board = []; // 1 = White (up, -1), 2 = Black AI (down, +1), 0 = empty
  let selected = null;
  let history = [];
  let winner = 0;
  let aiBusy = false;
  let btns = [];

  const gridEl = document.getElementById("bt-grid");
  const turnTag = document.getElementById("turn-tag");
  const cWhite = document.getElementById("c-white");
  const cBlack = document.getElementById("c-black");

  function cloneBoard(b) { return b.map(r => r.slice()); }

  function legalMovesFor(b, player) {
    const dir = player === 1 ? -1 : 1;
    const opp = player === 1 ? 2 : 1;
    const moves = [];
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        if (b[r][c] !== player) continue;
        const nr = r + dir;
        if (nr < 0 || nr >= N) continue;
        if (b[nr][c] === 0) moves.push([r, c, nr, c]);
        if (c > 0 && b[nr][c - 1] !== player) moves.push([r, c, nr, c - 1]);
        if (c < N - 1 && b[nr][c + 1] !== player) moves.push([r, c, nr, c + 1]);
      }
    }
    return moves;
  }

  function evalBoard(b) {
    let score = 0;
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        if (b[r][c] === 2) {
          if (r === N - 1) return 10000;
          score += 10 + r * r;
        } else if (b[r][c] === 1) {
          if (r === 0) return -10000;
          score -= 10 + (N - 1 - r) * (N - 1 - r);
        }
      }
    }
    return score;
  }

  function minimax(b, depth, alpha, beta, maximizing) {
    const ev = evalBoard(b);
    if (depth === 0 || Math.abs(ev) > 5000) return { score: ev, move: null };
    const player = maximizing ? 2 : 1;
    const moves = legalMovesFor(b, player);
    if (!moves.length) return { score: maximizing ? -9000 : 9000, move: null };
    let bestMove = moves[0];
    if (maximizing) {
      let best = -1e9;
      for (const mv of moves) {
        const nb = cloneBoard(b);
        nb[mv[2]][mv[3]] = 2; nb[mv[0]][mv[1]] = 0;
        const res = minimax(nb, depth - 1, alpha, beta, false).score;
        if (res > best) { best = res; bestMove = mv; }
        alpha = Math.max(alpha, best);
        if (beta <= alpha) break;
      }
      return { score: best, move: bestMove };
    } else {
      let best = 1e9;
      for (const mv of moves) {
        const nb = cloneBoard(b);
        nb[mv[2]][mv[3]] = 1; nb[mv[0]][mv[1]] = 0;
        const res = minimax(nb, depth - 1, alpha, beta, true).score;
        if (res < best) { best = res; bestMove = mv; }
        beta = Math.min(beta, best);
        if (beta <= alpha) break;
      }
      return { score: best, move: bestMove };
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
        btn.addEventListener("click", () => onSquareClick(r, c));
        gridEl.appendChild(btn);
        btns.push(btn);
      }
    }
  }

  function render() {
    const targets = new Set();
    if (selected) {
      const moves = legalMovesFor(board, 1).filter(m => m[0] === selected[0] && m[1] === selected[1]);
      moves.forEach(m => targets.add(m[2] * N + m[3]));
    }
    let wCnt = 0, bCnt = 0;
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const v = board[r][c];
        if (v === 1) wCnt++;
        else if (v === 2) bCnt++;
        const btn = btns[r * N + c];
        btn.innerHTML = v === 1 ? '<span class="pawn pawn-w"></span>' : (v === 2 ? '<span class="pawn pawn-b"></span>' : "");
        btn.classList.toggle("is-sel", Boolean(selected && selected[0] === r && selected[1] === c));
        btn.classList.toggle("is-target", targets.has(r * N + c));
      }
    }
    cWhite.textContent = String(wCnt);
    cBlack.textContent = String(bCnt);
    turnTag.classList.toggle("is-win", winner !== 0);
    if (winner === 1) turnTag.textContent = "White Wins — Breakthrough!";
    else if (winner === 2) turnTag.textContent = "Black AI Wins";
    else turnTag.textContent = aiBusy ? "AI Thinking..." : "White to Move (Up)";
  }

  function onSquareClick(r, c) {
    if (winner || aiBusy) return;
    if (board[r][c] === 1) {
      selected = [r, c];
      render();
      return;
    }
    if (selected) {
      const legal = legalMovesFor(board, 1).find(m => m[0] === selected[0] && m[1] === selected[1] && m[2] === r && m[3] === c);
      if (legal) {
        history.push(cloneBoard(board));
        board[r][c] = 1;
        board[selected[0]][selected[1]] = 0;
        selected = null;
        if (r === 0 || legalMovesFor(board, 2).length === 0) {
          winner = 1;
          render();
          return;
        }
        aiBusy = true;
        render();
        setTimeout(() => {
          const { move } = minimax(board, 2, -1e9, 1e9, true);
          if (move) {
            board[move[2]][move[3]] = 2;
            board[move[0]][move[1]] = 0;
            if (move[2] === N - 1 || legalMovesFor(board, 1).length === 0) winner = 2;
          } else {
            winner = 1;
          }
          aiBusy = false;
          render();
        }, 180);
      }
    }
  }

  function reset() {
    board = Array.from({ length: N }, (_, r) =>
      Array.from({ length: N }, () => (r < 2 ? 2 : (r >= N - 2 ? 1 : 0)))
    );
    selected = null;
    history = [];
    winner = 0;
    aiBusy = false;
    render();
  }

  document.getElementById("btn-new").addEventListener("click", reset);
  document.getElementById("btn-undo").addEventListener("click", () => {
    if (!history.length || aiBusy) return;
    board = history.pop();
    winner = 0;
    selected = null;
    render();
  });

  buildBoard();
  reset();
})();
