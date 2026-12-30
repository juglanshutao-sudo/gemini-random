const canvas = document.getElementById("loom");
const ctx = canvas ? canvas.getContext("2d") : null;
const TILES = [
  [0, 0, 0, 0], [0, 0, 1, 1], [0, 1, 0, 1], [0, 1, 1, 0],
  [1, 0, 0, 1], [1, 0, 1, 0], [1, 1, 0, 0], [1, 1, 1, 1],
];
const EDGE_COLORS = ["#38bdf8", "#f59e0b", "#34d399", "#f472b6"];
let cachedGrid = null, cachedCols = 0;

function buildGrid(rows, cols) {
  const g = Array.from({ length: rows }, () => Array(cols).fill(-1));
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const cands = [];
      for (let i = 0; i < TILES.length; i++) {
        const [n, , , w] = TILES[i];
        if (r > 0 && TILES[g[r - 1][c]][2] !== n) continue;
        if (c > 0 && TILES[g[r][c - 1]][1] !== w) continue;
        cands.push(i);
      }
      g[r][c] = cands[Math.floor(Math.random() * cands.length)];
    }
  }
  return g;
}

function drawTile(x, y, sz, tile, style) {
  const [n, e, s, w] = tile;
  if (style === "triangles") {
    const cx = x + sz / 2, cy = y + sz / 2;
    const tris = [
      [[x, y], [x + sz, y], [cx, cy], EDGE_COLORS[n]],
      [[x + sz, y], [x + sz, y + sz], [cx, cy], EDGE_COLORS[e]],
      [[x + sz, y + sz], [x, y + sz], [cx, cy], EDGE_COLORS[s]],
      [[x, y + sz], [x, y], [cx, cy], EDGE_COLORS[w]],
    ];
    tris.forEach(([a, b, c, col]) => {
      ctx.fillStyle = col; ctx.beginPath();
      ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]);
      ctx.closePath(); ctx.fill();
    });
  } else {
    ctx.fillStyle = "#111827"; ctx.fillRect(x, y, sz, sz);
    const mids = [[x + sz / 2, y], [x + sz, y + sz / 2], [x + sz / 2, y + sz], [x, y + sz / 2]];
    const vals = [n, e, s, w];
    for (let i = 0; i < 4; i++) {
      ctx.strokeStyle = EDGE_COLORS[vals[i]]; ctx.lineWidth = Math.max(3, sz * 0.14);
      ctx.beginPath(); ctx.moveTo(mids[i][0], mids[i][1]);
      ctx.quadraticCurveTo(x + sz / 2, y + sz / 2, mids[(i + 1) % 4][0], mids[(i + 1) % 4][1]);
      ctx.stroke();
    }
  }
}

function render() {
  if (!ctx) return;
  const cols = Number(document.getElementById("colsSlider").value);
  const style = document.getElementById("styleSel").value;
  const sz = canvas.width / cols;
  const rows = Math.ceil(canvas.height / sz);
  if (!cachedGrid || cachedCols !== cols) { cachedGrid = buildGrid(rows, cols); cachedCols = cols; }
  const g = cachedGrid;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  for (let r = 0; r < rows; r++)
    for (let c = 0; c < cols; c++)
      drawTile(c * sz, r * sz, sz, TILES[g[r][c]], style);
}

if (typeof document !== "undefined" && canvas) {
  document.getElementById("regenBtn").addEventListener("click", () => { cachedGrid = null; render(); });
  document.getElementById("styleSel").addEventListener("change", render);
  document.getElementById("colsSlider").addEventListener("input", render);
  document.getElementById("exportBtn").addEventListener("click", () => {
    const a = document.createElement("a"); a.download = "wang-tiles.png"; a.href = canvas.toDataURL(); a.click();
  });
  render();
}
