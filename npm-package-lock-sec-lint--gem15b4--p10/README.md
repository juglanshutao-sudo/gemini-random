# Zero-Dependency npm package.json & package-lock.json Supply-Chain Auditor

- **项目编号**：`npm-package-lock-sec-lint--gem15b4--p10`（批次 `20261230-gem-15b4` / 槽位 `P10`）
- **分类**：D · 物理仿真与开发工作流
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`npm_supply_lint.py`

## 简介
Zero-dependency Python CLI auditing npm package.json and package-lock.json (v1 nested dependencies + v2/v3 packages) against 6 supply-chain security rules (NPM-001..NPM-006) with strict SHA-384/512 SRI regex validation, peerDependencies checks, GitHub shorthand unpinned-ref detection, and extended lifecycle hook auditing.

## 真实需求证据
JavaScript/Node.js engineering teams face frequent supply-chain attacks via malicious install hooks, unpinned mutable tags/branches, missing SRI hashes, or insecure tarball URLs; a zero-dependency lockfile auditor runs cleanly in air-gapped CI environments.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Added recursive lockfile v1 nested dependencies traversal, strict ^sha(384|512)-[A-Za-z0-9+/]+=*$ SRI validation, peerDependencies and extended lifecycle hooks (prepublishOnly, preuninstall, postuninstall, preprepare, postprepare), GitHub shorthand/canary/beta/rc/>=0.0.0/ftp:// detection, and clean JSON decode error handling.

## 权威参考
- [npm Official Documentation — package-lock.json & Integrity Hashes](https://docs.npmjs.com/cli/v10/configuring-npm/package-lock-json)
- [OpenSSF Supply Chain Security Best Practices for npm](https://github.com/ossf/wg-best-practices-os-developers)
- [W3C Subresource Integrity (SRI) Specification](https://www.w3.org/TR/SRI/)
