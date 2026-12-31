# Bech32 / Bech32m (BIP-173 / BIP-350) SegWit 地址编解码引擎

- **批次 / 槽位**: `20270101-g43d` / `P14`
- **类别**: `E` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `src/core.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
零外部依赖实现 BIP-173（Bech32）与 BIP-350（Bech32m）BCH Polymod 校验和、5/8 比特转换及比特币 SegWit v0/v1 (Taproot) 地址严格编解码与官方向量校验引擎。

## 核心机制与 V2 关键结论
V2 修复 create_checksum 对非法 spec 静默回退至 BECH32_CONST 的缺陷（P0），并使 decode_segwit_address 支持大小写不敏感的 expected_hrp 匹配。

## 参照项目与差距分析
- https://github.com/sipa/bech32
- https://github.com/bitcoin/bips
- https://github.com/rust-bitcoin/rust-bech32

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **整改摘要**: R5 发现 create_checksum('bc', [0], spec='typo') 静默回退（P0）及大写 expected_hrp 被拒。V2 全部修复并新增严格校验回归测试。
- **视觉检查**: `not_applicable_library_engine`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
