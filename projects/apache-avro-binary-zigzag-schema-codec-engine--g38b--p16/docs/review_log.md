# Review & Iteration Log — P16 (apache-avro-binary-zigzag-schema-codec-engine--g38b--p16)

## 1. 参照项目调研 (>=3 真实参照与差距分析)
- https://github.com/apache/avro
- https://github.com/msgpack/msgpack-python
- https://github.com/grantjenks/python-sortedcontainers

- **差距分析**: 官方 apache/avro Python 包体积较大且依赖外部安装；本引擎提供零依赖、可审计的 Avro 核心二进制与 Schema 校验内核。

## 2. 独立对抗评审与 V2 整改复验
- **评审角色**: 1 independent adversarial reviewer (R5 Functional & Code QA)
- **主要问题与整改**: R5 指出 float/double 接受 bool/str 破坏 union 分派（P0）、负块计数缺乏上限保护（P0）以及非零起始偏移跳过尾随字节校验（P1）。V2 全部修复并补充严格回归单测。
- **V2 实测与验收结论**: V2 响应 R5 评审，禁止 float/double 接收 bool/str 防止 union 分支错配、为负数块计数的 array/map 解码加入内存上限防止畸形载荷 OOM，并严格拒绝末尾多余脏字节。
- **视觉核验状态**: `not_applicable_library_engine`
- **自动化测试**: `python3 -m unittest discover -s tests -v` 全部通过（V2 整改后新增针对性回归测试）。

## 3. 环境限制如实记录
- 远端推送：`completed_local_pending_remote_push`（当前沙箱无 GitHub PAT，通过完整多分支归档与一键推送命令交付）。
- 浏览器渲染：`blocked_by_sandbox_chromium_zygote`（无头 Chromium 受沙箱 zygote 限制；Web 作品通过 `node --check web/app.js` 与 Python 内核单测验证，探索项目 4 面板 PNG 图表均已完成真实视觉检查）。
