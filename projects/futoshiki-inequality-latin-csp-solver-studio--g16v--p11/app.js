(() => {
  const N = 5;
  const givens = { "0,0": 2, "2,2": 3, "4,4": 1 };
  const ineqs = [
    [[0, 1], [0, 2]],
    [[1, 0], [2, 0]],
    [[2, 3], [2, 4]],
    [[3, 2], [4, 2]],
    [[4, 0], [4, 1]],
  ];

  const gridEl = document.getElementById("grid");
  const statusEl = document.getElementById("status");
  const metricRevs = document.getElementById("metricRevs");
  const metricNodes = document.getElementById("metricNodes");

  const inputs = {};
  const opMap = {};
  const opEls = {};

  for (const [a, b] of ineqs) {
    if (a[0] === b[0]) {
      opMap[`${a[0] * 2},${a[1] * 2 + 1}`] = a[1] < b[1] ? "<" : ">";
    } else {
      opMap[`${a[0] * 2 + 1},${a[1] * 2}`] = a[0] < b[0] ? "∧" : "∨";
    }
  }

  function clearMarks() {
    for (const k of Object.keys(inputs)) {
      inputs[k].classList.remove("invalid");
    }
    for (const k of Object.keys(opEls)) {
      opEls[k].classList.remove("invalid");
    }
  }

  function setStatus(msg, tone) {
    statusEl.textContent = msg;
    statusEl.classList.remove("ok", "err");
    if (tone === "ok" || tone === "err") statusEl.classList.add(tone);
  }

  function focusCell(r, c) {
    const clampedR = (r + N) % N;
    const clampedC = (c + N) % N;
    inputs[`${clampedR},${clampedC}`].focus();
  }

  for (let r = 0; r < 2 * N - 1; r++) {
    for (let c = 0; c < 2 * N - 1; c++) {
      if (r % 2 === 0 && c % 2 === 0) {
        const rr = r / 2;
        const cc = c / 2;
        const key = `${rr},${cc}`;
        const inp = document.createElement("input");
        inp.type = "text";
        inp.inputMode = "numeric";
        inp.pattern = "[1-5]";
        inp.className = "cell";
        inp.maxLength = 1;
        inp.setAttribute("role", "gridcell");
        inp.setAttribute(
          "aria-label",
          givens[key]
            ? `Row ${rr + 1}, Column ${cc + 1}, given ${givens[key]}`
            : `Row ${rr + 1}, Column ${cc + 1}`
        );

        if (givens[key]) {
          inp.value = String(givens[key]);
          inp.readOnly = true;
        }

        inp.addEventListener("input", () => {
          const cleaned = inp.value.replace(/[^1-5]/g, "");
          inp.value = cleaned.slice(0, 1);
          inp.classList.remove("solved", "invalid");
          clearMarks();
        });

        inp.addEventListener("keydown", (e) => {
          if (e.key === "ArrowRight") { e.preventDefault(); focusCell(rr, cc + 1); }
          else if (e.key === "ArrowLeft") { e.preventDefault(); focusCell(rr, cc - 1); }
          else if (e.key === "ArrowDown") { e.preventDefault(); focusCell(rr + 1, cc); }
          else if (e.key === "ArrowUp") { e.preventDefault(); focusCell(rr - 1, cc); }
        });

        inputs[key] = inp;
        gridEl.appendChild(inp);
      } else {
        const sp = document.createElement("span");
        const glyph = opMap[`${r},${c}`] || "";
        sp.className = glyph ? "op" : "op empty";
        sp.textContent = glyph;
        sp.setAttribute("aria-hidden", glyph ? "false" : "true");
        if (glyph) {
          opEls[`${r},${c}`] = sp;
        }
        gridEl.appendChild(sp);
      }
    }
  }

  function solveCSP() {
    let revisions = 0;
    let branches = 0;
    const dom = {};

    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const v = parseInt(inputs[`${r},${c}`].value, 10);
        dom[`${r},${c}`] = v >= 1 && v <= N ? [v] : [1, 2, 3, 4, 5];
      }
    }

    function ac3(d) {
      const q = Object.keys(d);
      while (q.length) {
        const k = q.shift();
        if (!d[k].length) return false;
        const [r, c] = k.split(",").map(Number);

        if (d[k].length === 1) {
          const val = d[k][0];
          for (let i = 0; i < N; i++) {
            for (const pk of [`${r},${i}`, `${i},${c}`]) {
              if (pk !== k && d[pk].includes(val)) {
                d[pk] = d[pk].filter((x) => x !== val);
                revisions++;
                if (!d[pk].length) return false;
                q.push(pk);
              }
            }
          }
        }

        for (const [a, b] of ineqs) {
          const ka = `${a[0]},${a[1]}`;
          const kb = `${b[0]},${b[1]}`;
          const minA = Math.min(...d[ka]);
          const maxB = Math.max(...d[kb]);

          const nb = d[kb].filter((x) => x > minA);
          if (nb.length !== d[kb].length) {
            d[kb] = nb;
            revisions++;
            if (!nb.length) return false;
            q.push(kb);
          }

          const na = d[ka].filter((x) => x < maxB);
          if (na.length !== d[ka].length) {
            d[ka] = na;
            revisions++;
            if (!na.length) return false;
            q.push(ka);
          }
        }
      }
      return true;
    }

    function bt(d) {
      branches++;
      if (!ac3(d)) return null;
      const rem = Object.keys(d).filter((k) => d[k].length > 1);
      if (!rem.length) return d;
      rem.sort((x, y) => d[x].length - d[y].length);
      const pick = rem[0];
      for (const v of d[pick]) {
        const cp = {};
        for (const k of Object.keys(d)) cp[k] = d[k].slice();
        cp[pick] = [v];
        const res = bt(cp);
        if (res) return res;
      }
      return null;
    }

    const solution = bt(dom);
    return { solution, revisions, branches };
  }

  document.getElementById("solveBtn").addEventListener("click", () => {
    clearMarks();
    const { solution, revisions, branches } = solveCSP();
    metricRevs.textContent = String(revisions);
    metricNodes.textContent = String(branches);
    if (!solution) {
      setStatus("Unsatisfiable configuration. Clear conflicting entries and retry.", "err");
      return;
    }
    for (const k of Object.keys(solution)) {
      const inp = inputs[k];
      const wasEmpty = inp.value !== String(solution[k][0]);
      inp.value = String(solution[k][0]);
      if (!givens[k] && (wasEmpty || inp.classList.contains("solved"))) {
        inp.classList.add("solved");
      }
    }
    setStatus(`Solved via AC-3 + MRV (${revisions} revisions, ${branches} nodes).`, "ok");
  });

  document.getElementById("checkBtn").addEventListener("click", () => {
    clearMarks();
    const g = Array.from({ length: N }, (_, r) =>
      Array.from({ length: N }, (_, c) => parseInt(inputs[`${r},${c}`].value, 10) || 0)
    );

    for (let i = 0; i < N; i++) {
      if (new Set(g[i]).size !== N || g[i].includes(0)) {
        for (let c = 0; c < N; c++) inputs[`${i},${c}`].classList.add("invalid");
        setStatus(`Row ${i + 1} is incomplete or contains duplicate digits.`, "err");
        return;
      }
      const col = g.map((row) => row[i]);
      if (new Set(col).size !== N) {
        for (let r = 0; r < N; r++) inputs[`${r},${i}`].classList.add("invalid");
        setStatus(`Column ${i + 1} contains duplicate digits.`, "err");
        return;
      }
    }

    for (const [a, b] of ineqs) {
      if (!(g[a[0]][a[1]] < g[b[0]][b[1]])) {
        inputs[`${a[0]},${a[1]}`].classList.add("invalid");
        inputs[`${b[0]},${b[1]}`].classList.add("invalid");
        const opKey = a[0] === b[0]
          ? `${a[0] * 2},${a[1] * 2 + 1}`
          : `${a[0] * 2 + 1},${a[1] * 2}`;
        if (opEls[opKey]) opEls[opKey].classList.add("invalid");
        setStatus(`Inequality violated at (${a[0] + 1},${a[1] + 1}) < (${b[0] + 1},${b[1] + 1}).`, "err");
        return;
      }
    }

    setStatus("Valid Futoshiki solution! All Latin-square and inequality rules satisfied.", "ok");
  });

  document.getElementById("resetBtn").addEventListener("click", () => {
    clearMarks();
    for (const k of Object.keys(inputs)) {
      inputs[k].value = givens[k] ? String(givens[k]) : "";
      inputs[k].classList.remove("solved");
    }
    metricRevs.textContent = "—";
    metricNodes.textContent = "—";
    setStatus("Reset to initial givens.");
  });
})();
