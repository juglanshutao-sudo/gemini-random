# Easy as ABC (End View) 4×4 首见字母谜题与唯一解实验室

- **项目 ID**：`easy-as-abc-4x4-endview-puzzle-lab--gem59e2--p04`
- **所属批次**：`20261231-gem-59e2`（P04）
- **分类**：B · 纸笔逻辑谜题与唯一解求解验证实验室
- **入口文件**：`index.html`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

实现经典 Easy as ABC（End View）4×4 交互式谜题（每行每列恰含 A/B/C 及 1 空格，边界线索指明该方向首个可见字母）与 Python 完备求解验证器 `verify_easy_as_abc.py`，内置 ABC-1/ABC-2 两道关卡均经穷举验证唯一解。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS：独立运行 `verify_easy_as_abc.py` 验证 ABC-1 与 ABC-2 均为唯一解（SOLUTIONS=1），前端四向首见字母判定正确。
- **V3**：复跑 `verify_easy_as_abc.py` 确认 ABC-1 与 ABC-2 严格唯一解并完成全盘验收。

## 权威参照（≥ 3 项）

- [Puzzle Baron / End View (Easy as ABC) Rules](https://www.janko.at/Raetsel/Abc-End-View/index.htm)
- [GMPuzzles — Easy as ABC (ABC End View) Rules](https://www.gmpuzzles.com/blog/easy-as-abc-rules-and-info/)
- [Puzz.link — Easy as ABC Specification](https://puzz.link/rules.html?easyasabc)
