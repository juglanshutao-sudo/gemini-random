# 黑体辐射普朗克定律、维恩位移与斯特藩-玻尔兹曼实验室 (`blackbody-planck-wien-lab--gem16c1--p14`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P14` · **类别**：`F（交互式科普与教学实验）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`index.html`

## 简介

交互式黑体辐射频谱可视化，实时对比普朗克量子辐射曲线与瑞利-金斯紫外灾难发散，联动维恩位移峰值与斯特藩-玻尔兹曼 T⁴ 总辐通量。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #3 核验 SI 常数与方程完全准确，但指出 verify_planck.py 仅覆盖 5778 K 且低温 1500 K 长波截断误差升至 3.37e-4（MINOR）。
- **V3 修复与复验**：将 verify_planck.py 扩展为 1500 K / 5778 K / 12000 K 三温区对数波长积分（20 nm–300,000 nm），相对误差均降至 1.66e-6 以下全部 PASS。

## 权威参照

- [NIST CODATA 2022 Fundamental Physical Constants](https://physics.nist.gov/cuu/Constants/)
- [Max Planck (1901) — On the Law of Distribution of Energy in the Normal Spectrum (Annalen der Physik)](https://onlinelibrary.wiley.com/doi/10.1002/andp.19013090310)
- [Rybicki & Lightman — Radiative Processes in Astrophysics (Wiley)](https://onlinelibrary.wiley.com/doi/book/10.1002/9783527618170)
