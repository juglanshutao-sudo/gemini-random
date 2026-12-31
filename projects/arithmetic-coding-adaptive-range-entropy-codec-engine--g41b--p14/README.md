# 自适应区间算术熵编码引擎 (ARC2 Adaptive Range Codec)

- **批次与槽位**: `20270101-g41b` / `P14`
- **分类**: `E` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/arith_codec.py`

## 1. 项目概述
零第三方依赖的自适应 0 阶 32 位无进位区间算术编解码引擎，支持周期频次重缩放、CRC32 完整性校验与防 OOM 输出上限保护。

## 2. 核心机制与 V2 实测结果
V2 将流头升级为 ARC2（32 位长度 + 32 位 CRC32）彻底杜绝截断流静默补零，修复无进位区间归一化中 top-byte 匹配与 rng<BOT 分支优先级错误（消除全 0xFF 长流与截断流的零区间死循环），新增 max_output_bytes 防护并通过空/单字节/4KB 重复/全 256 字节/2KB 随机字节无损往返与截断拒收单测。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro
- https://github.com/grantjenks/python-sortedcontainers

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent functional & code QA reviewer (R5)
- **评审与整改摘要**: R5 发现截断流静默补零与头长度无界分配，V2 复测阶段同时捕获并修复归一化分支死循环缺陷，全面通过无损往返与异常拒收测试。
- **视觉/静态验证**: `not_applicable_python_engine`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
