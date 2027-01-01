(function () {
  const cv = document.getElementById("cv");
  if (!cv) return;
  const ctx = cv.getContext("2d");
  const msg = document.getElementById("msg");
  const DIRS = [[-1,-1],[-1,0],[-1,1],[0,-1],[0,1],[1,-1],[1,0],[1,1]];
  let board = [], turn = 1;

  function init() {
    board = Array.from({ length: 8 }, () => Array(8).fill(0));
    board[3][3] = 2; board[4][4] = 2; board[3][4] = 1; board[4][3] = 1;
    turn = 1;
    draw();
  }

  function flipsFor(b, r, c, p) {
    if (b[r][c] !== 0) return [];
    const opp = 3 - p, all = [];
    for (const [dr, dc] of DIRS) {
      const line = [];
      let nr = r + dr, nc = c + dc;
      while (nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b[nr][nc] === opp) {
        line.push([nr, nc]); nr += dr; nc += dc;
      }
      if (line.length && nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b[nr][nc] === p) all.push(...line);
    }
    return all;
  }

  function legalMoves(b, p) {
    const out = [];
    for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {
      const fl = flipsFor(b, r, c, p);
      if (fl.length) out.push([r, c, fl]);
    }
    return out;
  }

  function draw() {
    const cell = cv.width / 8;
    ctx.clearRect(0, 0, cv.width, cv.height);
    const leg = legalMoves(board, turn);
    const legSet = new Set(leg.map(([r, c]) => `${r},${c}`));
    let bCnt = 0, wCnt = 0;
    for (let r = 0; r < 8; r++) {
      for (let c = 0; c < 8; c++) {
        ctx.strokeStyle = "#047857";
        ctx.strokeRect(c * cell, r * cell, cell, cell);
        if (board[r][c] === 1) bCnt++;
        if (board[r][c] === 2) wCnt++;
        if (board[r][c] !== 0) {
          ctx.beginPath();
          ctx.arc((c + 0.5) * cell, (r + 0.5) * cell, cell * 0.38, 0, Math.PI * 2);
          ctx.fillStyle = board[r][c] === 1 ? "#020617" : "#f8fafc";
          ctx.fill();
        } else if (legSet.has(`${r},${c}`)) {
          ctx.beginPath();
          ctx.arc((c + 0.5) * cell, (r + 0.5) * cell, cell * 0.12, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(250, 204, 21, 0.7)";
          ctx.fill();
        }
      }
    }
    msg.textContent = `Black: ${bCnt} | White: ${wCnt} | Turn: ${turn === 1 ? "Black" : "White"} (${leg.length} moves)`;
  }

  function play(r, c) {
    const fl = flipsFor(board, r, c, turn);
    if (!fl.length) return false;
    board[r][c] = turn;
    for (const [fr, fc] of fl) board[fr][fc] = turn;
    turn = 3 - turn;
    if (!legalMoves(board, turn).length && legalMoves(board, 3 - turn).length) turn = 3 - turn;
    draw();
    return true;
  }

  cv.addEventListener("click", (e) => {
    const rect = cv.getBoundingClientRect();
    const c = Math.floor(((e.clientX - rect.left) * (cv.width / rect.width)) / (cv.width / 8));
    const r = Math.floor(((e.clientY - rect.top) * (cv.height / rect.height)) / (cv.height / 8));
    if (r >= 0 && r < 8 && c >= 0 && c < 8) play(r, c);
  });
  document.getElementById("resetBtn").addEventListener("click", init);
  document.getElementById("aiBtn").addEventListener("click", () => {
    const moves = legalMoves(board, turn);
    if (!moves.length) return;
    moves.sort((a, b) => {
      const cornerA = (a[0] === 0 || a[0] === 7) && (a[1] === 0 || a[1] === 7) ? 100 : 0;
      const cornerB = (b[0] === 0 || b[0] === 7) && (b[1] === 0 || b[1] === 7) ? 100 : 0;
      return (cornerB + b[2].length) - (cornerA + a[2].length);
    });
    play(moves[0][0], moves[0][1]);
  });
  init();
})();
