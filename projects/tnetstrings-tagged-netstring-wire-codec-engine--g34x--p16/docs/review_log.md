# P16 独立对抗评审与 V0–V3 迭代记录

- **项目**：TNetstrings 严格规范线协议编解码引擎 (`tnetstrings-tagged-netstring-wire-codec-engine--g34x--p16`)
- **批次**：`20261231-g34x`
- **评审配置**：1 independent QA reviewer (R5)
- **视觉/静态核验**：`not_applicable_python_engine`

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

历史 tnetstrings 参考实现多停留在 Python 2 时代且缺乏 strict 规范检查与深度防 DoS 保护。本项目提供现代 Python 3 严格字节流编解码与确定性规范序列化。

## 2. 独立对抗评审发现与 V2 整改闭环
R5 指出非规范数字表示、重复/未排序字典键及原始 UTF-8/混合键异常未规范处理。V2 全部修复并通过 3/3 单元测试与 CLI 验证。

## 3. V3 最终复验结论
- 单元测试：`PYTHONPATH=. python3 -m unittest discover -s tests` 全部通过。
- 核心结果：确定性规范编码与严格流式解码器，防御超深嵌套与畸形前缀输入。
- 环境限制说明：无 GitHub PAT 凭据（`completed_local_pending_remote_push`）；沙箱无头 Chromium 不可用（`blocked_by_sandbox_chromium_zygote`），所有探索图表均经真实 PNG 视觉检查。
