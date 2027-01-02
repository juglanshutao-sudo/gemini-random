const PUZZLES = {
  classic: [[0,0,3],[0,2,4],[0,4,2],[2,0,2],[2,2,3],[2,4,2],[4,0,1],[4,2,3],[4,4,2]],
  trap: [[0,0,2],[0,4,3],[2,0,3],[2,2,2],[2,4,3],[4,0,2],[4,2,1],[4,4,2]]
};

const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const st = document.getElementById("status");
const puzSel = document.getElementById("puzSel");
const mSatisfied = document.getElementById("mSatisfied");
const mBridges = document.getElementById("mBridges");
const mCrossings = document.getElementById("mCrossings");

let islands = [];
let edges = [];
let counts = {};
let hoverEdgeKey = null;

function setStatus(text, tone = "info") {
  st.textContent = text;
  st.className = "status-banner";
  if (tone === "solved") st.classList.add("is-solved");
  else if (tone === "error") st.classList.add("is-error");
}

function pos(isl) {
  return [60 + isl.c * 85, 60 + isl.r * 85];
}

function edgesCross(e1, e2) {
  const a1 = islands[e1[0]];
  const a2 = islands[e1[1]];
  const b1 = islands[e2[0]];
  const b2 = islands[e2[1]];
  const aHoriz = a1.r === a2.r;
  const bHoriz = b1.r === b2.r;
  if (aHoriz === bHoriz) return false;
  const h1 = aHoriz ? a1 : b1;
  const h2 = aHoriz ? a2 : b2;
  const v1 = aHoriz ? b1 : a1;
  const v2 = aHoriz ? b2 : a2;
  const hRow = h1.r;
  const hMinC = Math.min(h1.c, h2.c);
  const hMaxC = Math.max(h1.c, h2.c);
  const vCol = v1.c;
  const vMinR = Math.min(v1.r, v2.r);
  const vMaxR = Math.max(v1.r, v2.r);
  return vCol > hMinC && vCol < hMaxC && hRow > vMinR && hRow < vMaxR;
}

function getCrossings(activeEdges) {
  const crossed = new Set();
  let pairCount = 0;
  for (let i = 0; i < activeEdges.length; i++) {
    for (let j = i + 1; j < activeEdges.length; j++) {
      if (edgesCross(activeEdges[i], activeEdges[j])) {
        pairCount++;
        crossed.add(`${activeEdges[i][0]}-${activeEdges[i][1]}`);
        crossed.add(`${activeEdges[j][0]}-${activeEdges[j][1]}`);
      }
    }
  }
  return { pairCount, crossed };
}

function init(name) {
  islands = PUZZLES[name].map(([r, c, t], id) => ({ id, r, c, t }));
  edges = [];
  counts = {};
  hoverEdgeKey = null;
  const map = new Map(islands.map((i) => [`${i.r},${i.c}`, i.id]));
  for (const isl of islands) {
    for (const [dr, dc] of [[0, 1], [1, 0]]) {
      let r = isl.r + dr;
      let c = isl.c + dc;
      while (r <= 4 && c <= 4) {
        if (map.has(`${r},${c}`)) {
          const v = map.get(`${r},${c}`);
          edges.push([isl.id, v]);
          counts[`${isl.id}-${v}`] = 0;
          break;
        }
        r += dr;
        c += dc;
      }
    }
  }
  setStatus("Click between two aligned islands to cycle 0 / 1 / 2 bridges.");
  draw();
}

function drawChartGrid() {
  ctx.fillStyle = "#E6F0F5";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // Subtle rhumb / survey grid lines
  ctx.strokeStyle = "rgba(19, 42, 64, 0.08)";
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const p = 60 + i * 85;
    ctx.beginPath();
    ctx.moveTo(p, 26);
    ctx.lineTo(p, 434);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(26, p);
    ctx.lineTo(434, p);
    ctx.stroke();
  }

  // Border frame ticks
  ctx.strokeStyle = "rgba(19, 42, 64, 0.22)";
  ctx.lineWidth = 1;
  ctx.strokeRect(18, 18, canvas.width - 36, canvas.height - 36);
}

function draw() {
  drawChartGrid();

  const deg = new Array(islands.length).fill(0);
  const activeEdges = [];
  let totalBridges = 0;

  for (const [u, v] of edges) {
    const key = `${u}-${v}`;
    const cnt = counts[key];
    deg[u] += cnt;
    deg[v] += cnt;
    totalBridges += cnt;
    if (cnt > 0) activeEdges.push([u, v]);
  }

  const { pairCount, crossed } = getCrossings(activeEdges);

  // Subtle hover guide along clickable aligned channel
  if (hoverEdgeKey) {
    const found = edges.find(([u, v]) => `${u}-${v}` === hoverEdgeKey);
    if (found) {
      const [x1, y1] = pos(islands[found[0]]);
      const [x2, y2] = pos(islands[found[1]]);
      ctx.save();
      ctx.strokeStyle = "rgba(2, 132, 199, 0.28)";
      ctx.lineWidth = 16;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
      ctx.restore();
    }
  }

  // Draw bridges
  for (const [u, v] of edges) {
    const key = `${u}-${v}`;
    const cnt = counts[key];
    if (cnt === 0) continue;
    const [x1, y1] = pos(islands[u]);
    const [x2, y2] = pos(islands[v]);
    const horiz = y1 === y2;
    const isCrossed = crossed.has(key);
    ctx.strokeStyle = isCrossed ? "#B91C1C" : "#0284C7";
    ctx.lineWidth = 4.2;
    ctx.lineCap = "round";
    if (cnt === 1) {
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
    } else {
      const off = 5.5;
      for (const s of [-off, off]) {
        ctx.beginPath();
        if (horiz) {
          ctx.moveTo(x1, y1 + s);
          ctx.lineTo(x2, y2 + s);
        } else {
          ctx.moveTo(x1 + s, y1);
          ctx.lineTo(x2 + s, y2);
        }
        ctx.stroke();
      }
    }
  }

  // Draw islands with coastal halo ring
  let satisfied = 0;
  for (const isl of islands) {
    const [x, y] = pos(isl);
    const isOk = deg[isl.id] === isl.t;
    const isOver = deg[isl.id] > isl.t;
    if (isOk) satisfied++;

    // Coastal contour ring
    ctx.fillStyle = "rgba(19, 42, 64, 0.08)";
    ctx.beginPath();
    ctx.arc(x, y, 27, 0, Math.PI * 2);
    ctx.fill();

    // Island disc
    ctx.fillStyle = isOk ? "#047857" : isOver ? "#B91C1C" : "#FFFFFF";
    ctx.beginPath();
    ctx.arc(x, y, 22, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = isOk ? "#047857" : isOver ? "#B91C1C" : "#132A40";
    ctx.lineWidth = 2.2;
    ctx.stroke();

    // Target number
    ctx.fillStyle = isOk || isOver ? "#FFFFFF" : "#132A40";
    ctx.font = '700 18px system-ui, -apple-system, "Segoe UI", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(String(isl.t), x, y + 0.5);
  }

  mSatisfied.textContent = `${satisfied} / ${islands.length}`;
  mBridges.textContent = String(totalBridges);
  mCrossings.textContent = String(pairCount);
}

function validate() {
  const deg = new Array(islands.length).fill(0);
  const active = [];
  for (const [u, v] of edges) {
    const c = counts[`${u}-${v}`];
    if (c > 0) {
      deg[u] += c;
      deg[v] += c;
      active.push([u, v]);
    }
  }

  const { pairCount } = getCrossings(active);
  if (pairCount > 0) {
    setStatus(`Crossing violation: ${pairCount} bridge pair(s) intersect.`, "error");
    draw();
    return;
  }

  for (const isl of islands) {
    if (deg[isl.id] !== isl.t) {
      setStatus(`Island (${isl.r},${isl.c}) needs ${isl.t}, currently has ${deg[isl.id]}.`, "error");
      return;
    }
  }

  // Connectivity BFS (fixed from original undefined activePairs bug)
  const adj = Array.from({ length: islands.length }, () => []);
  active.forEach(([u, v]) => {
    adj[u].push(v);
    adj[v].push(u);
  });
  const vis = new Set([0]);
  const q = [0];
  while (q.length) {
    const u = q.shift();
    adj[u].forEach((v) => {
      if (!vis.has(v)) {
        vis.add(v);
        q.push(v);
      }
    });
  }
  if (vis.size !== islands.length) {
    setStatus(`Disconnected: ${vis.size}/${islands.length} islands connected.`, "error");
    return;
  }
  setStatus("SOLVED! All bridge counts, non-crossing, and connectivity rules satisfied.", "solved");
}

function findNearestEdge(clientX, clientY) {
  const rect = canvas.getBoundingClientRect();
  const scaleX = canvas.width / rect.width;
  const scaleY = canvas.height / rect.height;
  const mx = (clientX - rect.left) * scaleX;
  const my = (clientY - rect.top) * scaleY;
  let best = null;
  let bestD = 26;
  for (const [u, v] of edges) {
    const [x1, y1] = pos(islands[u]);
    const [x2, y2] = pos(islands[v]);
    const len2 = (x2 - x1) ** 2 + (y2 - y1) ** 2;
    const t = Math.max(0.15, Math.min(0.85, ((mx - x1) * (x2 - x1) + (my - y1) * (y2 - y1)) / len2));
    const d = Math.hypot(mx - (x1 + t * (x2 - x1)), my - (y1 + t * (y2 - y1)));
    if (d < bestD) {
      bestD = d;
      best = `${u}-${v}`;
    }
  }
  return best;
}

canvas.addEventListener("pointermove", (e) => {
  const hit = findNearestEdge(e.clientX, e.clientY);
  if (hit !== hoverEdgeKey) {
    hoverEdgeKey = hit;
    draw();
  }
});

canvas.addEventListener("pointerleave", () => {
  if (hoverEdgeKey !== null) {
    hoverEdgeKey = null;
    draw();
  }
});

canvas.addEventListener("click", (e) => {
  const best = findNearestEdge(e.clientX, e.clientY);
  if (best) {
    counts[best] = (counts[best] + 1) % 3;
    draw();
  }
});

puzSel.addEventListener("change", (e) => init(e.target.value));
document.getElementById("checkBtn").addEventListener("click", validate);
document.getElementById("resetBtn").addEventListener("click", () => init(puzSel.value));

init("classic");
