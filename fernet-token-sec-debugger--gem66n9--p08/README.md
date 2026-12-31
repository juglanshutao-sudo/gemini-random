# Fernet 加密令牌（AES-128-CBC + HMAC-SHA256）离线解剖与安全调试器

- **项目编号**：`P08` (`fernet-token-sec-debugger--gem66n9--p08`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

纯本地零网络请求的 Fernet Token 规范调试器，完整拆解 Version(0x80)、64-bit Timestamp、128-bit IV、AES-128-CBC 密文与 HMAC-SHA256 签名，内置官方规范测试向量（解密校验为 'hello'），并基于 WebCrypto API 实现离线 HMAC 验签、明文 UTF-8/二进制十六进制回退解密与越界时间戳防护。

## 真实需求证据

Python cryptography.fernet 广泛用于后端会话、加密 Cookie 与微服务凭据封装，排障时常需在不把生产密钥上传第三方网站的前提下离线检查 Fernet Token 版本字节（0x80）、64 位大端时间戳过期/时钟偏移、128 位 IV、AES-CBC 密文对齐及 HMAC-SHA256 验签解密。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出超大 64 位时间戳调用 new Date().toISOString() 会抛 RangeError、未清除 token 中间换行空格、WebCrypto 缺失/解密异常未 try/catch、二进制明文缺少 UTF-8 fatal 校验与 hex 回退。
- **V3**：已全部修复：加入 Math.abs(ts*1000)<=8.64e15 越界防护与 TIMESTAMP_OUT_OF_RANGE 告警、正则剥离全部空白字符、包裹 subtleCrypto 检查与 try/catch、采用 TextDecoder('utf-8',{fatal:true}) 并在二进制明文时安全回退十六进制输出；Node VM 专项复验 3/3 通过。

## 权威参照（≥3）

- [Fernet (Symmetric Encryption) Official Specification](https://github.com/fernet/spec/blob/master/Spec.md)
- [Python cryptography Library — Fernet Documentation](https://cryptography.io/en/latest/fernet/)
- [W3C Web Cryptography API Specification (SubtleCrypto)](https://www.w3.org/TR/WebCryptoAPI/)
