# OpenSSH `authorized_keys` 离线安全调试与加固器

- **项目编号**：`openssh-authorized-keys-sec-debugger--gem84g9--p08`
- **所属批次**：`20270101-gem-84g9`（槽位 `P08`，类别 `C`）
- **探索研发**：否 | **真实需求证据**：是 | **独立评审数**：1
- **入口文件**：`index.html`

## 简介

纯前端 100% 离线 OpenSSH `authorized_keys` 解析、安全审计与最小权限加固生成器：检测已废弃 `ssh-dss` 与传统 `ssh-rsa`、无 `restrict` 保护的强制命令、逗号列表中的 `from="*"`、在 `restrict` 之后重新开启转发的选项、空 `principals=""` 的 `cert-authority`、过期/格式错误的 `expiry-time` 以及重复公钥，并一键生成加固配置。

## 运行与验证

直接在浏览器打开 `index.html`，粘贴 `authorized_keys` 内容或加载内置示例即可离线审计与生成加固结果。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-B 确认 XSS 防护 `escHtml` PASS，同时检出硬编码日期 `20270101`、缺失 `keyBlob` 未报错、逗号 `from` 列表通配符、空 `principals`、`restrict` 后重开转发及畸形 `expiry-time` → V3 全部修复并经 Node.js VM 复验通过。

## 参考资料

- [OpenSSH Manual — sshd(8) AUTHORIZED_KEYS FILE FORMAT](https://man.openbsd.org/sshd#AUTHORIZED_KEYS_FILE_FORMAT)
- [Mozilla Infosec — OpenSSH Security Guidelines](https://infosec.mozilla.org/guidelines/openssh)
- [NIST SP 800-131A Rev. 2 — Transitioning Cryptographic Algorithms](https://csrc.nist.gov/publications/detail/sp/800-131a/rev-2/final)
