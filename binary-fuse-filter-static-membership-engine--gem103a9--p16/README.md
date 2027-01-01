# Binary Fuse Filter (Graf & Lemire 2022) 三元静态概率成员查询引擎

- **项目编号**：`binary-fuse-filter-static-membership-engine--gem103a9--p16`
- **所属批次**：`20270102-gem-103a9`（槽位 `P16`）
- **分类**：C（安全审计与实用工程工具）
- **入口文件**：`binary_fuse.py`
- **迭代阶段**：V3（已完成）
- **独立评审数**：1

## 项目简介

依据 Graf & Lemire (2022, ACM JEA) 实现的 3-wise Binary Fuse Filter 静态集合成员过滤引擎，支持 8-bit/16-bit 指纹与剥离（peeling）构造；n=5,000 自测实现 0% 假阴性、8-bit 空间开销 10.65 bits/key、20,000 次独立探测实测误报率 FPR8=0.3400%（理论 0.39%）、FPR16=0.0000%，构建耗时 15.94 ms，2 万次查询耗时 15.19 ms。

## V3 评审修复与复验

依据独立评审（Reviewer-A，MINOR）在构造函数中增加无符号 64 位整数键值域校验（越界或非整数立即抛出 ValueError），防止超 64 位键在 mod 2^64 截断后碰撞导致隐蔽剥离失败，复验自测与越界回归全部通过。

## 权威参照（≥3）

- [Graf, T. M. & Lemire, D. (2022): Binary Fuse Filters: Fast and Smaller Than Xor Filters (ACM JEA)](https://doi.org/10.1145/3510449)
- [FastFilter / xor_singleheader Official Reference Implementation](https://github.com/FastFilter/xor_singleheader)
- [Graf, T. M. & Lemire, D. (2020): Xor Filters: Faster and Smaller Than Bloom and Cuckoo Filters (ACM JEA)](https://doi.org/10.1145/3376122)
