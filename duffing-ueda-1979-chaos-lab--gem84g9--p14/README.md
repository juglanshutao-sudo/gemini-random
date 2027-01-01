# Duffing-Ueda (1979) 周期驱动混沌与庞加莱截面实验室

- **项目编号**：`duffing-ueda-1979-chaos-lab--gem84g9--p14`
- **所属批次**：`20270101-gem-84g9`（槽位 `P14`，类别 `A`）
- **探索研发**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html / verify_ueda.py`

## 简介

纯前端交互式复现上田睆亮 (Ueda 1979) 无线性恢复项受迫非线性振子 x'' + kx' + x³ = B cos t 的经典日文碎形庞加莱截面（stroboscopic section t = 2πn）与相轨演化，支持实时切换驱动幅值 B 并对照 `verify_ueda.py` 的 Benettin 最大李雅普诺夫指数（B=7.0: +0.11423, B=7.5: +0.09768, B=8.0: +0.11001）。

## 运行与验证

浏览器打开 `index.html` 交互观察 Ueda 庞加莱截面，或运行 `python3 verify_ueda.py` 复现李雅普诺夫指数。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-A 运行 `verify_ueda.py` 核验三档驱动幅值 B=7.0/7.5/8.0 的最大李雅普诺夫指数与前端 `LYAP_REF` 精确匹配，判定 PASS。

## 参考资料

- [Ueda (1979) — Randomly Transitional Phenomena in the System Governed by Duffing's Equation (J. Stat. Phys.)](https://doi.org/10.1007/BF01011512)
- [Strogatz — Nonlinear Dynamics and Chaos](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
- [Scholarpedia — Ueda Attractor](http://www.scholarpedia.org/article/Ueda_attractor)
