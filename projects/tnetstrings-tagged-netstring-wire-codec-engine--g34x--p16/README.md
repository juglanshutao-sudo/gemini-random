# TNetstrings 严格规范线协议编解码引擎

- **批次与槽位**：`20261231-g34x` / `P16`
- **分类**：`G`（交互/系统引擎）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/tnetstrings.py`

## 项目概述
遵循 TNetstrings 规范的零依赖二进制线协议编解码器，支持 bytes/int/float/bool/None/list/dict 嵌套类型、长度前缀流式解码、严格规范模式 (strict) 与嵌套深度上限防护。

## 核心机制与 V2 整改亮点
V2 补全严格规范校验（拒绝前导零/非规范整数浮点、重复字典键、未排序键及非 UTF-8/混合键崩溃），并新增 CLI 编解码测试入口。

> **实测结论**：确定性规范编码与严格流式解码器，防御超深嵌套与畸形前缀输入。

## 参考项目与差距分析
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**：历史 tnetstrings 参考实现多停留在 Python 2 时代且缺乏 strict 规范检查与深度防 DoS 保护。本项目提供现代 Python 3 严格字节流编解码与确定性规范序列化。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
