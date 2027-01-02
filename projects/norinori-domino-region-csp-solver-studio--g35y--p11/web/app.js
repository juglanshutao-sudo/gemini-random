const PRESETS = {
  classic_4x4: [[0,0,1,1],[0,0,1,1],[2,2,3,3],[2,2,3,3]],
  quad_4x4: [[0,0,0,1],[0,2,1,1],[2,2,3,1],[2,3,3,3]]
};
const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const presetEl = document.getElementById("preset"), statusEl = document.getElementById("status");
let regions = PRESETS.classic_4x4;
function makeEmpty(reg) { return Array.from({length: reg.length}, () => Array(reg[0].length).fill(0)); }
function cellSize(reg) { return Math.floor(Math.min(cv.width / reg[0].length, cv.height / reg.length)); }
let shaded = makeEmpty(regions);
function draw() {
  const H = regions.length, W = regions[0].length, cell = cellSize(regions);
  ctx.fillStyle = "#090d12"; ctx.fillRect(0, 0, cv.width, cv.height);
  for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
    ctx.fillStyle = shaded[r][c] ? "#58a6ff" : "#161b22";
    ctx.fillRect(c*cell+2, r*cell+2, cell-4, cell-4);
    ctx.strokeStyle = "#30363d"; ctx.lineWidth = 1; ctx.strokeRect(c*cell, r*cell, cell, cell);
    ctx.strokeStyle = "#f0f6fc"; ctx.lineWidth = 4;
    if (r === 0 || regions[r-1][c] !== regions[r][c]) { ctx.beginPath(); ctx.moveTo(c*cell, r*cell); ctx.lineTo((c+1)*cell, r*cell); ctx.stroke(); }
    if (c === 0 || regions[r][c-1] !== regions[r][c]) { ctx.beginPath(); ctx.moveTo(c*cell, r*cell); ctx.lineTo(c*cell, (r+1)*cell); ctx.stroke(); }
  }
}
function validate(reg, sh) {
  const H = reg.length, W = reg[0].length, counts = {};
  for (let r=0;r<H;r++) for (let c=0;c<W;c++) counts[reg[r][c]] = (counts[reg[r][c]]||0) + sh[r][c];
  for (const k in counts) if (counts[k] !== 2) return false;
  const vis = Array.from({length:H}, () => Array(W).fill(false));
  for (let r=0;r<H;r++) for (let c=0;c<W;c++) if (sh[r][c] && !vis[r][c]) {
    let q = [[r,c]], sz = 0; vis[r][c] = true;
    while (q.length) { const [cr,cc] = q.shift(); sz++; for (const [dr,dc] of [[-1,0],[1,0],[0,-1],[0,1]]) { const nr=cr+dr,nc=cc+dc; if (nr>=0&&nr<H&&nc>=0&&nc<W&&sh[nr][nc]&&!vis[nr][nc]) { vis[nr][nc]=true; q.push([nr,nc]); } } }
    if (sz !== 2) return false;
  }
  return true;
}
function solveJS(reg, maxNodes = 100000) {
  const H = reg.length, W = reg[0].length, sh = makeEmpty(reg), asg = Array.from({length:H},()=>Array(W).fill(false));
  let nodes = 0;
  function ok() {
    const cnt = {}, unk = {};
    for (let r=0;r<H;r++) for (let c=0;c<W;c++) { const id=reg[r][c]; cnt[id]=(cnt[id]||0)+sh[r][c]; unk[id]=(unk[id]||0)+(asg[r][c]?0:1); }
    for (const id in cnt) if (cnt[id]>2 || cnt[id]+unk[id]<2) return false;
    for (let r=0;r<H;r++) for (let c=0;c<W;c++) if (sh[r][c]) {
      let s=0, u=0;
      for (const [dr,dc] of [[-1,0],[1,0],[0,-1],[0,1]]) { const nr=r+dr,nc=c+dc; if (nr>=0&&nr<H&&nc>=0&&nc<W) { if (sh[nr][nc]) s++; else if (!asg[nr][nc]) u++; } }
      if (s>1 || s+u<1) return false;
    }
    return true;
  }
  function dfs(i) {
    if (++nodes > maxNodes) return false;
    if (i === H*W) return validate(reg, sh);
    const r = Math.floor(i/W), c = i%W; asg[r][c] = true;
    for (const v of [1, 0]) { sh[r][c] = v; if (ok() && dfs(i+1)) return true; }
    sh[r][c] = 0; asg[r][c] = false; return false;
  }
  return dfs(0) ? sh : null;
}
cv.onclick = (e) => {
  const rect = cv.getBoundingClientRect(), cell = cellSize(regions);
  const c = Math.floor(((e.clientX - rect.left) * (cv.width / rect.width)) / cell);
  const r = Math.floor(((e.clientY - rect.top) * (cv.height / rect.height)) / cell);
  if (r>=0 && r<regions.length && c>=0 && c<regions[0].length) { shaded[r][c] ^= 1; draw(); statusEl.textContent = validate(regions, shaded) ? "Solved!" : "In progress"; }
};
presetEl.onchange = () => { regions = PRESETS[presetEl.value]; shaded = makeEmpty(regions); draw(); statusEl.textContent = "Loaded preset"; };
document.getElementById("solve").onclick = () => { const s = solveJS(regions); if (s) { shaded = s; draw(); statusEl.textContent = "Solved by CSP!"; } else statusEl.textContent = "No solution"; };
document.getElementById("clear").onclick = () => { shaded = makeEmpty(regions); draw(); statusEl.textContent = "Cleared"; };
draw();
