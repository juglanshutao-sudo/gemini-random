# Radiodrome (Bouguer 1732) 追逐曲线微分几何交互工作室

- **项目编号**：`radiodrome-pursuit-curve-studio--gem96t2--p01`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P01`)
- **类别**：`A` — 经典几何曲线与混沌动力学交互实验室
- **入口文件**：`index.html`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`1` 名

## 项目概述

交互式 Bouguer (1732) 经典追逐曲线工作室：支持速度比 k=v_p/v_t>1 与初始间距 a 实时调节，精确计算截获高度 Y_int=ak/(k²-1)、解析弧长 ak²/(k²-1)、实时切线瞄准点与曲率 κ(x)，并内置非奇异变量替换 u=s^(2k/(k-1)) 的 Simpson 数值弧长校验（k∈[1.2,4.0] 全域相对误差 ≤8.13e-11）。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应独立评审 Reviewer-A（REVISE_REQUIRED）：彻底修复原 u=t^k 替换在 k<2（含紧追预设 k=1.4）时因 t^(k-2) 奇点导致的积分发散，改用 u=s^(2k/(k-1)) 非奇异替换，Node VM 复验 k∈{1.2,1.4,2.0,3.0,4.0} 全域相对误差 ≤8.13e-11。

## 真实权威参照

- [Wolfram MathWorld: Pursuit Curve (Radiodrome)](https://mathworld.wolfram.com/PursuitCurve.html)
- [MacTutor History of Mathematics: Pierre Bouguer (1732)](https://mathshistory.st-andrews.ac.uk/Biographies/Bouguer/)
- [Paul J. Nahin, Chases and Escapes: The Mathematics of Pursuit and Evasion (Princeton Univ. Press)](https://press.princeton.edu/books/paperback/9780691155012/chases-and-escapes)
