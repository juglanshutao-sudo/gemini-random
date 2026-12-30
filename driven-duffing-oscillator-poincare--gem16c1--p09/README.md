# 受驱 Duffing 非线性振子相空间与庞加莱截面实验室 (`driven-duffing-oscillator-poincare--gem16c1--p09`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P09` · **类别**：`D（科学计算与物理仿真）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`index.html`

## 简介

双势阱受驱阻尼 Duffing 振子 x''+δx'-x+x³=γcos(ωt) 四阶龙格-库塔积分器，支持 Period-1/2/4 倍周期分岔与混沌奇异吸引子庞加莱截面交互探索。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #3 实测发现预设 p4（γ=0.37）实际产生 5 个庞加莱簇而非 4 周期，且 verify_duffing.py 未覆盖 p2/p4 预设（MINOR）。
- **V3 修复与复验**：将 Period-4 预设校准为 γ=0.29（严格 4 簇），并扩展 verify_duffing.py 覆盖全部 4 预设（p1=1, p2=2, p4=4, chaos=53）与混沌敏感性发散（2.6112）全部通过。

## 权威参照

- [Steven H. Strogatz — Nonlinear Dynamics and Chaos (3rd ed., CRC Press)](https://www.routledge.com/Nonlinear-Dynamics-and-Chaos-With-Applications-to-Physics-Biology-Chemistry/Strogatz/p/book/9780367026509)
- [Scholarpedia — Duffing Oscillator](http://www.scholarpedia.org/article/Duffing_oscillator)
- [Guckenheimer & Holmes — Nonlinear Oscillations, Dynamical Systems, and Bifurcations of Vector Fields](https://link.springer.com/book/10.1007/978-1-4612-1140-2)
