# 汉明(8,4) SECDED 与块交织突发纠错信道模拟器 (Hamming SECDED & Block Interleaving ECC Sim)

- **批次 / 槽位**: `20261230-g15u` / `P16`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/hamming_ecc.py`
- **独立评审**: 1 独立评审 (Interactive / Physics / Systems)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

从零实现扩展汉明码 Hamming(8,4) 单错纠正/双错检测（SECDED）编解码器及深度可调块交织器（Block Interleaver），端到端模拟信道突发位翻转（Burst Error）的无损恢复与超界双错告警。

## 核心机制

将 4-bit 半字节编码为最小海明距离 d_min=4 的 8-bit 码字，结合深度 D 块交织将连续 D-bit 突发错误分散到 D 个独立码字中逐一单错纠正，并在突发长度达到 D+1 时准确触发双错检出。

## V2–V3 实测结果与验收结论

通过全部 16 种半字节穷举测试（0 错/全 8 种单错 100% 纠正/全 28 种双错 100% 检出）、depth=4 下 4-bit 突发零丢包恢复、5-bit 突发双错告警及非法参数越界拦截测试。

## V2 独立对抗评审整改摘要

- 补齐 encode_hamming84/decode_hamming84 及交织编解码的严格边界校验（拦截 depth<=0、越界 nibble/codeword 与非 8*depth 整数倍截断比特流）。
- 在文档中明确 Hamming(8,4) 最小距离 d_min=4 的 3-bit 误纠理论边界，并新增 depth+1 突发双错检出与越界参数单测。

## 参考项目与文献

- https://vtda.org/pubs/BSTJ/vol29-1950/articles/bstj29-2-147.pdf
- https://en.wikipedia.org/wiki/Hamming_code
- https://en.wikipedia.org/wiki/Error_correction_code
- https://fit.neu.edu.vn/en/post/hamming-codes-detecting-and-correcting-bit-errors-in-data-transmission-and-storage
