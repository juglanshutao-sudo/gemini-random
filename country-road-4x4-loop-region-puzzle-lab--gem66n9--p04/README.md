# Country Road 乡间小路 4×4 区域单访闭环谜题交互与唯一解实验室

- **项目编号**：`P04` (`country-road-4x4-loop-region-puzzle-lab--gem66n9--p04`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：B · 离散逻辑谜题与唯一解求解验证器
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

经典 Nikoli Country Road 4×4 区域单进单出闭环谜题交互实验室，严格执行单闭环、每区域单进单出、区域数字线索及跨区无相邻空格规则；附 verify_country_road.py 全周期枚举验证器，实测 CR-1（长度 12）与 CR-2（长度 14）均严格唯一解（SOLUTIONS=1）。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 A 评 PASS：独立 Python 回溯与 verify_country_road.py 均确认 CR-1（len 12）与 CR-2（len 14）唯一解通过，前后端区域划分、线索与环路坐标逐项一致。
- **V3**：统一整理 index.html 与 verify_country_road.py 至同一项目目录并复跑唯一解校验通过。

## 权威参照（≥3）

- [Nikoli — Country Road Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/country_road/)
- [Ishikawa, T. et al. — NP-Completeness of Country Road & Loop Puzzles](https://doi.org/10.1007/978-3-642-25486-4)
- [Puzz.link — Country Road Interactive Rule Specification](https://puzz.link/rules.html?country)
