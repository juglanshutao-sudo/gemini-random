# 自适应区间算术编码无损熵压缩引擎 (Adaptive Range Coding)

- **批次 / 槽位**: `20261231-g38b` / `P14`
- **分类**: `E` | **探索研发**: `False` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/range_codec.py`

## 简介
零依赖纯 Python 实现的 32-bit 无进位溢出区间编码（Range Coding）与自适应频率模型无损压缩引擎，支持字节流编解码、香农熵下界对比与畸形码流防御。

## 核心机制与 V2 整改实测
V2 响应 R5 评审，增加解码端伪造超大长度头 DoS 上限校验、修复解码边界 code < low 异常与香农熵 -0.0 符号规范化，通过全量编解码往返与畸形输入单测。

## 参照项目与差距分析
- https://github.com/numpy/numpy
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro

**差距分析**: Python 标准库未暴露可教学/可定制概率模型的自适应算术区间编码器；本引擎提供透明、带安全边界校验的纯 Python 实现。

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R5 Functional & Code QA)
- **视觉检查**: `not_applicable_library_engine`
- **结论**: R5 发现伪造 4 字节长度头可触发内存/CPU DoS、截断码流导致 code < low 越界及空串熵返回 -0.0。V2 全部修复并新增畸形码流防御单测。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
