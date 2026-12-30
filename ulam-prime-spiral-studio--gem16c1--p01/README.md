# Ulam 素数螺旋与二次多项式工作室 (`ulam-prime-spiral-studio--gem16c1--p01`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P01` · **类别**：`A（视觉与图形艺术）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`index.html`

## 简介

交互式 Ulam / Sacks 素数螺旋可视化，支持 Euler n²+n+41 等素数生成多项式高亮、合数断点标红与素数定理 π(N) 对比。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #1 指出偶数平方 N 下外圈轻微偏移半格且多项式合数断点（如 n=40 时 1681=41²）不可见（MINOR）。
- **V3 修复与复验**：改为按实际 max(|x|,|y|) 居中缩放，并以暗红色绘制高亮多项式上的合数断点，保留 JS 语法校验通过。

## 权威参照

- [M. L. Stein, S. M. Ulam & M. B. Wells, A Visual Display of Some Properties of the Distribution of Primes (AMM, 1964)](https://www.jstor.org/stable/2312588)
- [Robert Sacks — NumberSpiral (Sacks Archimedes Prime Spiral)](http://www.numberspiral.com/)
- [OEIS A005846 — Euler's Prime-Generating Polynomial n² + n + 41](https://oeis.org/A005846)
