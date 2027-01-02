# Design System — Regular Expression NFA → DFA Compiler Workbench

## Aesthetic Direction
**Clean Compiler Workbench**: Crisp technical paper surface (`#F8FAFC`), deep slate ink (`#0F172A`), cobalt automata edges (`#1D4ED8`), emerald accept states (`#047857`), and crimson ReDoS hazard alerts (`#B91C1C`). Directly executes `src/regex_automata.js` (`buildThompsonNFA`, `subsetConstructionDFA`, `minimizeDFA`, `matchDFA`, `detectReDoSRisk`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F8FAFC`
- `--surface`: `#FFFFFF`
- `--ink`: `#0F172A` (17.8:1 on `#FFFFFF`)
- `--muted`: `#475569` (7.5:1 on `#FFFFFF`)
- `--cobalt`: `#1D4ED8` (6.7:1 on `#FFFFFF`, white text 6.7:1)
- `--emerald`: `#047857` (5.5:1 on `#FFFFFF`, `#065F46` 7.5:1 on `#ECFDF5`)
- `--crimson`: `#B91C1C` (6.4:1 on `#FFFFFF`)

## Layout Architecture
Top compiler input bar (Regex pattern input, Test string input, Preset chips including ReDoS `(a+)+b`, Minimize DFA toggle) above an interactive SVG minimized/subset DFA state diagram with active execution path highlighting, paired with a live ReDoS security banner and step-by-step transition trace.
