# V0–V3 迭代与独立对抗评审记录 — P11 (nonogram-picross-line-propagation-csp-solver-studio--g40a--p11)

## 1. 参照项目调研与差距分析
- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/grantjenks/python-sortedcontainers

- **差距定位**: 在保持纯 Python / 标准 Web 零构建开销的前提下，补齐了参照生态中常见的边界输入防护、单线程可复现计时或离线配置规则覆盖。

## 2. 独立对抗评审记录
- **评审角色**: 1 independent QA reviewer (R5)
- **发现与整改**: R5 查出 verify_nonogram 非法值漏检、line_possibilities 负线索越界及前端硬编码答案。V2 全部修复并升级为真实前端 CSP 传播求解。

## 3. V2 复验与视觉核查结论
- **单元测试**: 100% 通过 (`PYTHONPATH=.:src python3 -m unittest discover -s tests -v`)
- **视觉/静态核查**: `blocked_by_sandbox_chromium_zygote`
- **最终状态**: `V3` (`completed_local_pending_remote_push`)
