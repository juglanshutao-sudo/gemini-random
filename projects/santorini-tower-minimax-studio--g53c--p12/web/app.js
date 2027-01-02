const c = document.getElementById("board"), ctx = c.getContext("2d");
for (let r = 0; r < 5; r++) for (let k = 0; k < 5; k++) { ctx.strokeStyle = "#2b6cb0"; ctx.strokeRect(k * 80, r * 80, 80, 80); }
