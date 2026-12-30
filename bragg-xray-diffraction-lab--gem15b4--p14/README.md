# Bragg X-Ray Crystal Diffraction & Debye-Scherrer Powder Ring Lab

- **项目编号**：`bragg-xray-diffraction-lab--gem15b4--p14`（批次 `20261230-gem-15b4` / 槽位 `P14`）
- **分类**：F · 科学计算与物理实验
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介
Interactive X-ray powder diffraction laboratory computing allowed cubic (hkl) reflections for FCC, BCC, and SC lattices via Bragg's Law (2d sinθ = λ), exact cubic multiplicity m_hkl, Lorentz-Polarization powder intensities, 2D Debye-Scherrer rings, 1D 2θ diffractogram, plus an independent Python Cu Kα verifier.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Implemented exact cubic multiplicity m_hkl (verified Cu FCC (111) m=8, (200) m=6), physical Lorentz-Polarization powder intensity normalized to 100%, dynamic hMax = ceil(2a/λ), and removed raw LaTeX delimiters.

## 权威参考
- [Bragg, W. H. & Bragg, W. L. (1913) The Reflection of X-Rays by Crystals — Proc. R. Soc. Lond. A](https://doi.org/10.1098/rspa.1913.0040)
- [Cullity, B. D. & Stock, S. R. (2001) Elements of X-Ray Diffraction (3rd ed.) — Prentice Hall](https://en.wikipedia.org/wiki/Bragg%27s_law)
- [International Tables for Crystallography — Volume C: Mathematical, Physical and Chemical Tables](https://it.iucr.org/)
