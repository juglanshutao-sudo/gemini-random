# Norinori 多米诺区域约束逻辑谜题求解工作室

- **批次 / 槽位**: `20261231-g35y` / `P11`
- **类别**: `Category B` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `web/index.html`

## 项目简介
面向 Nikoli 经典纸笔谜题 Norinori（每区域恰涂黑 2 格且全盘黑格严格构成互不邻接的 1×2 多米诺）的交互工作室与精确回溯 CSP 求解器，支持实时规则违例高亮、多解唯一性检验与逐步提示。

## 核心机制与 V2 整改亮点
V2 增加空棋盘与不规则锯齿网格输入校验防止 IndexError，并将前端渲染与求解器重构为动态 N×M 尺寸自适应。

## 关键实测指标
Python CSP solver unittest PASS (including empty/ragged grid guards); web/app.js node --check PASS with dynamic NxM board rendering.

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m http.server 8000  # 然后访问 web/index.html
```

## 参照项目与差距分析
- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/scipy/scipy

**差距分析**：相较 pzprjs 仅做规则判题，本项目内置带剪枝的精确回溯求解器、唯一解验证器与实时区域计数/多米诺连通性诊断高亮。
