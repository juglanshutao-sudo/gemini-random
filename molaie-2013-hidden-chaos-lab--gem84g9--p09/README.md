# Molaie (2013) 隐藏混沌吸引子三维实验室

- **项目编号**：`molaie-2013-hidden-chaos-lab--gem84g9--p09`
- **所属批次**：`20270101-gem-84g9`（槽位 `P09`，类别 `A`）
- **探索研发**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html / verify_molaie.py`

## 简介

复现 Molaie et al. (2013) 仅含单一稳定平衡点却涌现隐藏混沌吸引子的三维自治系统（SE1），提供 Canvas 3D 交互投影、轨道演化、参数 $a$ 扫描与 Benettin 最大李雅普诺夫指数实时核验：`verify_molaie.py` 实测 $\lambda_{\max}(0.05)=+0.07449$、$\lambda_{\max}(0.08)=+0.09764$、$\lambda_{\max}(0.12)=+0.10624$，与前端 `LYAP_REF` 精确一致至 5 位小数。

## 运行与验证

浏览器打开 `index.html` 交互旋转观察隐藏吸引子，或运行 `python3 verify_molaie.py` 复现李雅普诺夫指数计算。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-A 运行 `verify_molaie.py` 核验三组参数最大李雅普诺夫指数与前端 `LYAP_REF` 完全一致至 5 位小数，判定 PASS。

## 参考资料

- [Molaie, Jafari, Sprott & Golpayegani (2013) — Simple Chaotic Flows with One Stable Equilibrium (IJBC)](https://doi.org/10.1142/S0218127413501885)
- [Leonov & Kuznetsov (2013) — Hidden Attractors in Dynamical Systems (IJBC)](https://doi.org/10.1142/S0218127413300024)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
