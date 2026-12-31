# P14 独立对抗评审与 V0–V3 迭代记录

- **项目**：Levenshtein / Hirschberg 线性空间 / Ukkonen 带状序列比对引擎 (`levenshtein-hirschberg-ukkonen-banded-aligner-engine--g34x--p14`)
- **批次**：`20261231-g34x`
- **评审配置**：1 independent QA reviewer (R5)
- **视觉/静态核验**：`not_applicable_python_engine`

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/rapidfuzz/python-Levenshtein
- https://github.com/scipy/scipy

RapidFuzz 与 python-Levenshtein 侧重 C++ 扩展高速测距，不直接暴露 Hirschberg 线性空间回溯与 Ukkonen 带状阈值算法的透明对照实现。本项目适合教学、算法验证与无编译依赖比对。

## 2. 独立对抗评审发现与 V2 整改闭环
R5 发现 gap 字符冲突、max_k < 0 未校验及缺少 CLI 入口。V2 全部修复并通过 2/2 单元测试与 CLI 冒烟测试。

## 3. V3 最终复验结论
- 单元测试：`PYTHONPATH=. python3 -m unittest discover -s tests` 全部通过。
- 核心结果：Hirschberg 线性空间比对与全表 DP 编辑距离 100% 一致，Ukkonen 带状阈值精准截断。
- 环境限制说明：无 GitHub PAT 凭据（`completed_local_pending_remote_push`）；沙箱无头 Chromium 不可用（`blocked_by_sandbox_chromium_zygote`），所有探索图表均经真实 PNG 视觉检查。
