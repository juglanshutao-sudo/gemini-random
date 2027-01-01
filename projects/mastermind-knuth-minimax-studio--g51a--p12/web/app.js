const PALETTE = ["#ef4444", "#f59e0b", "#10b981", "#3b82f6", "#a855f7", "#ec4899"];
const canvas = typeof document !== "undefined" ? document.getElementById("c") : null;
const ctx = canvas ? canvas.getContext("2d") : null;
function score(secret, guess) {
  let b = 0, w = 0; const sc = {}, gc = {};
  for (let i = 0; i < secret.length; i++) {
    if (secret[i] === guess[i]) b++;
    else { sc[secret[i]] = (sc[secret[i]] || 0) + 1; gc[guess[i]] = (gc[guess[i]] || 0) + 1; }
  }
  for (const k of Object.keys(sc)) w += Math.min(sc[k], gc[k] || 0);
  return [b, w];
}
if (ctx) {
  ctx.fillStyle = "#0f172a"; ctx.fillRect(0, 0, canvas.width, canvas.height);
  PALETTE.forEach((col, i) => {
    ctx.fillStyle = col; ctx.beginPath(); ctx.arc(50 + i * 55, 60, 18, 0, Math.PI * 2); ctx.fill();
  });
}
