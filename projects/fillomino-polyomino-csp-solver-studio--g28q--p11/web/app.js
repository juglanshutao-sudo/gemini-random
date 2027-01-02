const CLUES = [
  [3, 0, 2, 0],
  [0, 1, 0, 4],
  [5, 0, 4, 0],
  [0, 5, 0, 1]
];
let grid = CLUES.map((r) => [...r]);
const palette = [
  "#FFFFFF",
  "#E0F2FE",
  "#DCFCE7",
  "#FEF3C7",
  "#FCE7F3",
  "#EDE9FE",
  "#FFEDD5"
];

function borderStyle(r, c, nr, nc) {
  const cur = grid[r][c];
  if (nr < 0 || nr >= 4 || nc < 0 || nc >= 4) {
    return "2.5px solid #1C1917";
  }
  const adj = grid[nr][nc];
  if (cur === 0 && adj === 0) {
    return "1px solid rgba(28, 25, 23, 0.22)";
  }
  if (cur !== adj) {
    return "2.5px solid #1C1917";
  }
  return "1px dashed rgba(28, 25, 23, 0.22)";
}

function render(overrideMsg) {
  const tb = document.getElementById("board");
  tb.innerHTML = "";
  for (let r = 0; r < 4; r++) {
    const tr = document.createElement("tr");
    for (let c = 0; c < 4; c++) {
      const td = document.createElement("td");
      const v = grid[r][c];
      const isClue = CLUES[r][c] !== 0;

      td.textContent = v || "";
      td.style.backgroundColor = palette[v % palette.length];
      td.style.borderTop = borderStyle(r, c, r - 1, c);
      td.style.borderBottom = borderStyle(r, c, r + 1, c);
      td.style.borderLeft = borderStyle(r, c, r, c - 1);
      td.style.borderRight = borderStyle(r, c, r, c + 1);
      td.setAttribute("role", "gridcell");

      if (isClue) {
        td.classList.add("is-clue");
        td.setAttribute("aria-label", `Row ${r + 1} column ${c + 1}, locked clue ${v}`);
      } else {
        td.tabIndex = 0;
        td.setAttribute("aria-label", `Row ${r + 1} column ${c + 1}, value ${v || "empty"}. Click or press 1 to 6.`);
        td.onclick = () => {
          grid[r][c] = (grid[r][c] + 1) % 7;
          render();
        };
        td.onkeydown = (e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            grid[r][c] = (grid[r][c] + 1) % 7;
            render();
            restoreFocus(r, c);
          } else if (e.key >= "1" && e.key <= "6") {
            e.preventDefault();
            grid[r][c] = Number(e.key);
            render();
            restoreFocus(r, c);
          } else if (e.key === "0" || e.key === "Backspace" || e.key === "Delete") {
            e.preventDefault();
            grid[r][c] = 0;
            render();
            restoreFocus(r, c);
          }
        };
      }
      tr.appendChild(td);
    }
    tb.appendChild(tr);
  }

  const valid = isValid(grid);
  const statusEl = document.getElementById("status");
  statusEl.classList.remove("is-valid", "is-error");
  if (overrideMsg) {
    statusEl.textContent = overrideMsg;
    if (overrideMsg.toLowerCase().includes("solved")) statusEl.classList.add("is-valid");
    if (overrideMsg.toLowerCase().includes("unsolvable")) statusEl.classList.add("is-error");
  } else if (valid) {
    statusEl.textContent = "Valid Fillomino!";
    statusEl.classList.add("is-valid");
  } else {
    statusEl.textContent = "Click empty cells to cycle 1-6";
  }
}

function restoreFocus(r, c) {
  const tb = document.getElementById("board");
  const cell = tb.rows[r]?.cells[c];
  if (cell) cell.focus();
}

function isValid(g) {
  const seen = Array.from({ length: 4 }, () => Array(4).fill(false));
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 4; c++) {
      const v = g[r][c];
      if (v <= 0) return false;
      if (seen[r][c]) continue;
      const q = [[r, c]];
      seen[r][c] = true;
      let sz = 0;
      while (q.length) {
        const [cr, cc] = q.shift();
        sz++;
        for (const [dr, dc] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
          const nr = cr + dr;
          const nc = cc + dc;
          if (nr >= 0 && nr < 4 && nc >= 0 && nc < 4 && !seen[nr][nc] && g[nr][nc] === v) {
            seen[nr][nc] = true;
            q.push([nr, nc]);
          }
        }
      }
      if (sz !== v) return false;
    }
  }
  return true;
}

function partialOk(g) {
  const seen = Array.from({ length: 4 }, () => Array(4).fill(false));
  const dirs = [[-1, 0], [1, 0], [0, -1], [0, 1]];
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 4; c++) {
      const v = g[r][c];
      if (v <= 0 || seen[r][c]) continue;
      const q = [[r, c]];
      seen[r][c] = true;
      const comp = [[r, c]];
      while (q.length) {
        const [cr, cc] = q.shift();
        for (const [dr, dc] of dirs) {
          const nr = cr + dr, nc = cc + dc;
          if (nr >= 0 && nr < 4 && nc >= 0 && nc < 4 && !seen[nr][nc] && g[nr][nc] === v) {
            seen[nr][nc] = true;
            q.push([nr, nc]);
            comp.push([nr, nc]);
          }
        }
      }
      if (comp.length > v) return false;
      if (comp.length < v) {
        const rSeen = Array.from({ length: 4 }, () => Array(4).fill(false));
        const rq = [];
        for (const [cr, cc] of comp) {
          rSeen[cr][cc] = true;
          rq.push([cr, cc]);
        }
        let reach = comp.length;
        while (rq.length && reach < v) {
          const [cr, cc] = rq.shift();
          for (const [dr, dc] of dirs) {
            const nr = cr + dr, nc = cc + dc;
            if (nr >= 0 && nr < 4 && nc >= 0 && nc < 4 && !rSeen[nr][nc] && (g[nr][nc] === 0 || g[nr][nc] === v)) {
              rSeen[nr][nc] = true;
              reach++;
              rq.push([nr, nc]);
            }
          }
        }
        if (reach < v) return false;
      }
    }
  }
  return true;
}

function solve(g) {
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 4; c++) {
      if (g[r][c] === 0) {
        const preferred = [];
        for (const [dr, dc] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
          const nr = r + dr, nc = c + dc;
          if (nr >= 0 && nr < 4 && nc >= 0 && nc < 4 && g[nr][nc] > 0 && !preferred.includes(g[nr][nc])) {
            preferred.push(g[nr][nc]);
          }
        }
        for (let v = 1; v <= 6; v++) {
          if (!preferred.includes(v)) preferred.push(v);
        }
        for (const v of preferred) {
          g[r][c] = v;
          if (partialOk(g) && solve(g)) return true;
          g[r][c] = 0;
        }
        return false;
      }
    }
  }
  return isValid(g);
}

document.getElementById("btnSolve").onclick = () => {
  grid = CLUES.map((r) => [...r]);
  const ok = solve(grid);
  render(ok ? "Solved!" : "Unsolvable puzzle!");
};
document.getElementById("btnReset").onclick = () => {
  grid = CLUES.map((r) => [...r]);
  render();
};
render();
