# 0h h1 (Takuzu) 4×4 双色平衡逻辑谜题与唯一解验证实验室

- **项目 ID**: `oh-hi-4x4-binary-balance-puzzle-lab--gem111i8--p04`
- **所属批次**: `20270102-gem-111i8`（槽位 `P04`，类别 `B · 组合逻辑谜题与回溯验证`）
- **入口文件**: `index.html`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

经典 0h h1 / Takuzu 4×4 双色约束谜题交互平台：禁止三连同色、每行每列红蓝各半、且任意两行或两列互不相同。配套 verify_ohhi.py 回溯器验证 OH-1（BLUES=[2,3,5,7,8,10,12,13]）与 OH-2（BLUES=[2,3,5,6,8,9,12,15]）均满足 SOLUTIONS=1。

## 运行方式

直接在现代浏览器中打开 `index.html` 即可交互运行（零外部构建依赖）。

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）直接给出 PASS：交互规则提示、冲突高亮与 Python 唯一解回溯器完全一致。
- **V3**: 保持代码与验证脚本一致，复跑 verify_ohhi.py 全部通过（SOLUTIONS=1）。

## 权威参照（≥ 3 条）

- [Q42 — 0h h1 Open-Source Logic Puzzle Specification](https://0hh1.com/)
- [de Biasi, M. (2012) — Binary Puzzle is NP-Complete](https://www.nearly42.org/vdisk/cstheory/binarypuzzlenpc.pdf)
- [Wikipedia — Takuzu / Binairo Mathematical Properties](https://en.wikipedia.org/wiki/Takuzu)
