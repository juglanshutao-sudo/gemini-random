# RFC 3492 Punycode 与 IDNA 国际化域名编解码引擎

- **批次 / 槽位**: `20270101-g43d` / `P15`
- **类别**: `G` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `src/core.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
严格遵循 RFC 3492 Bootstring 规范实现 Unicode-to-ASCII Punycode 偏置自适应编解码、31 位整数溢出防护与 xn-- IDNA 域名标签转换，与 Python 标准库及 RFC 3492 多语种官方向量逐字对齐。

## 核心机制与 V2 关键结论
V2 在 punycode_decode 中拒绝 UTF-16 代理项码位（0xD800..0xDFFF），在 encode_idna_domain 中强制 RFC 1035 单标签 <=63 字节与总长 <=253 字节上限，并补齐空串/纯 ASCII 回归测试。

## 参照项目与差距分析
- https://github.com/kjd/idna
- https://github.com/python/cpython
- https://github.com/servo/rust-url

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **整改摘要**: R5 指出解码未拦截代理项码位及域名标签缺少 63/253 字节长度护栏。V2 全部修复并通过全量回归单测。
- **视觉检查**: `not_applicable_library_engine`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
