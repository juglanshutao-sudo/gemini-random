# Zipline .env 自托管文件与短链服务器零依赖安全审计器

- **项目编号**：`zipline-env-filehost-sec-auditor--gem65m8--p10`
- **所属批次**：`20261231-gem-65m8`（槽位 `P10`）
- **类别**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_zipline.py`
- **独立评审数**：1

## 项目简介

针对热门开源自托管文件/截图托管平台 Zipline 的 .env 静态安全审计 CLI 工具，检测 CORE_SECRET 弱密钥、DATABASE_URL 明文口令与 TLS 缺失、CORE_RETURN_HTTPS/CORE_HTTPS 未启用、开放注册、对象存储密钥明文与上传配额缺失等 9 项安全规则。

## 真实需求证据

Zipline 自托管图床/文件服务在 Docker 部署中频繁出现 CORE_SECRET 沿用示例值、未强制 HTTPS 返回链接及公开注册未关闭导致被滥用为恶意文件托管点，亟需离线静态安全审计工具。

## 实测验证结果

--self-test PASS（bad_findings=9, good_findings=0）；兼容 true/false/yes/no/on/off/1/0 布尔值。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS（附小幅增强建议）：9 项规则准确无误，--self-test PASS（bad_findings=9, good_findings=0）；建议布尔解析兼容 on/off 写法。
- **V3**：已扩展布尔解析集合兼容 on/off 写法并完成边界验证，复跑 --self-test 全通过（bad_findings=9, good_findings=0）。

## 参考资料

- [Zipline Official Documentation — Configuration & Environment Variables](https://zipline.diced.sh/docs/config)
- [Zipline Official GitHub Repository](https://github.com/diced/zipline)
- [OWASP File Upload Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
