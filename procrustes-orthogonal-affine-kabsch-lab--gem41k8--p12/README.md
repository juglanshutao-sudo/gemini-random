# 3D 点云刚体配准（Kabsch SVD vs Horn 四元数 vs 仿射最小二乘）12 种子对照实验室

- **项目 ID**：`procrustes-orthogonal-affine-kabsch-lab--gem41k8--p12`
- **批次**：`20261231-gem-41k8`（槽位 `P12`）
- **分类**：D — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论**：`有条件成立`

## 简介

在 12 种子 3D 点云配准实验中验证 Kabsch SVD 与 Horn 单位四元数在 SO(3) 含噪刚体运动下精确等价（RMSE=0.1317，差值 <1e-16）并显著优于无约束仿射最小二乘（0.2072，t=-6.93）；而在各向异性剪切对照中仿射 LS 反超刚体配准（0.2072 vs 0.5977，t=+29.05）。官方结论：有条件成立。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `experiment.py` 核心实现与自动化测试/基准实验。
- **V2**：完成 3 名独立只读评审员代码/安全/统计审计。
- **V3**：3 名独立评审一致确认『有条件成立』结论与仿射等变性数学自洽；V3 按建议修复 fit_kabsch_svd 与 random_rotation 中 det==0 时 np.sign 返回 0 的退化边界缺陷，全量复验通过。

## 权威参照

- [Kabsch, W. (1976) — A solution for the best rotation to relate two sets of vectors, Acta Cryst. A32](https://journals.iucr.org/a/issues/1976/05/00/a12999/)
- [Horn, B. K. P. (1987) — Closed-form solution of absolute orientation using unit quaternions, JOSA A 4(4)](https://opg.optica.org/josaa/abstract.cfm?uri=josaa-4-4-629)
- [Umeyama, S. (1991) — Least-Squares Estimation of Transformation Parameters Between Two Point Patterns, IEEE TPAMI](https://ieeexplore.ieee.org/document/88573)
