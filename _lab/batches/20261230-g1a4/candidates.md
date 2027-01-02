# 批次候选池与立项记录 (`20261230-g1a4`)

- **生成时间**: 2026-12-30T00:41:00+09:00
- **拟立项总数**: 16（覆盖 A–G 全部 7 大类别）
- **探索研发项目**: 4 项（P01, P02, P03, P04）
- **真实需求项目**: 5 项（P05, P06, P07, P08, P09，覆盖全部实用软件）
- **实质差异备选**: 6 项（见文末备选池）

## 拟立项 16 项清单

| 槽位 | 目录 | 类别 | 探索 | 真实需求 | 核心机制 |
| --- | --- | --- | --- | --- | --- |
| P01 | `symplectic-pendulum-bench--g1a4--p01` | F 工程与科研 | 是 | 否 | 比较显式欧拉、RK4、Velocity Verlet、Yoshida 4阶与隐式中点法在Hénon-Heiles（可分）与双摆（不可分）哈密顿系统中的能量漂移、工作量-精度曲线与庞加莱截面 |
| P02 | `lora-rank-spectral-probe--g1a4--p02` | E/F AI与科研 | 是 | 否 | 在PyTorch受控多任务漂移基准上对比梯度SVD初始化LoRA（Spectral-LoRA）、标准LoRA与全量微调在不同秩r=1,2,4,8与独立调优学习率下的收敛速度与灾难性遗忘 |
| P03 | `lsh-vs-hnsw-recall-lab--g1a4--p03` | G/F 基础系统与科研 | 是 | 否 | 从零用Python/NumPy实现随机超平面LSH、乘积量化PQ与分层可导航小世界图HNSW，在聚类与高维均匀分布上对比Recall@10、距离比与距离计算次数 |
| P04 | `adaptive-mesh-heat-fdm--g1a4--p04` | F 工程与科研 | 是 | 否 | 二维瞬态热传导求解器，对比显式FDM、带Rannacher启动的Crank-Nicolson ADI与梯度驱动2:1平衡四叉树局部加密在L形散热片上的自由度-误差效率，并做矩形解析傅里叶校验 |
| P05 | `envguard-dotenv-linter--g1a4--p05` | C 实用独立软件 | 否 | 是 | 零依赖Python CLI，校验.env与.env.example漂移、保留export前缀与多行引号语义、交叉检查源码环境变量引用、识别高熵密钥泄露并输出SARIF 2.1.0与自动修复 |
| P06 | `srt-shift-qc-studio--g1a4--p06` | C/D 实用与创作软件 | 否 | 是 | 字幕SRT/WebVTT两点线性帧率漂移校准、CPS阅读速度与行数质检、0ms/-1ms重叠自动修复工具，提供Python CLI与本地浏览器时间轴工作室 |
| P07 | `sqlite-schema-diff-migrator--g1a4--p07` | C/G 实用开发工具 | 否 | 是 | SQLite模式差异比对与安全12步表重建迁移生成器，严格在事务外关闭PRAGMA foreign_keys并利用临时副本沙箱干跑校验行数与PRAGMA foreign_key_check |
| P08 | `csv-drift-profiler--g1a4--p08` | C/E 实用数据工具 | 否 | 是 | 零服务CLI数据集版本差异与分布漂移分析器，支持分位数抗极端离群值PSI、KS检验、JS散度与主键重复检查，输出CI退出码与独立HTML审计报告 |
| P09 | `cron-clash-planner--g1a4--p09` | C 实用独立软件 | 否 | 是 | Crontab与GitHub Actions定时任务碰撞分析器，结合任务耗时建模重叠热力图、模拟夏令时跳变/重复并给出最小偏移无冲突排期建议 |
| P10 | `tidal-lock-orbital-tug--g1a4--p10` | B 完整游戏 | 否 | 否 | 基于RK4/Verlet轨道力学与霍曼转移预测弧的拖船救援游戏，含燃料预算限幅、磁力系绳双向动量耦合、6个递进任务与无尽扇区 |
| P11 | `signal-circuit-triage--g1a4--p11` | B 完整游戏 | 否 | 否 | 双通道示波器与逻辑探针硬件故障推理游戏，内建AC/DC耦合、边沿触发、游标测量与确定性模拟/数字故障注入，在有限探针预算内定位8关故障器件 |
| P12 | `polytempo-pendulum-loom--g1a4--p12` | A 视觉与交互作品 | 否 | 否 | 结合Kuramoto耦合相位振子与复节奏钟摆的实时音画乐器，使用Web Audio前瞻时钟调度避免帧率抖动，支持音阶量化、相干度R监测与种子/PNG导出 |
| P13 | `bezier-font-foundry--g1a4--p13` | D 创作工具 | 否 | 否 | 参数化三次贝塞尔矢量字形与图标工坊，支持G1/尖点手柄修饰键、实时曲率梳、镜像对称、完整撤销/重做事务栈、字距预览带与SVG导出 |
| P14 | `local-rag-citation-workbench--g1a4--p14` | E AI工作流应用 | 否 | 否 | 本地零云端SQLite FTS5 BM25 + TF-IDF混合检索与证据核验工作台，提供段落级字符偏移精确引用、未支持声明/数值矛盾标注及Markdown证据包导出 |
| P15 | `rasterforge-3d-cpu--g1a4--p15` | G 基础系统 | 否 | 否 | 纯Python/NumPy从零编写的CPU三维软件光栅化器，支持OBJ解析、左上填充规则、透视校正1/w插值、Z-buffer、Blinn-Phong着色与float32 G-buffer调试视图 |
| P16 | `tinyscheme-bytecode-vm--g1a4--p16` | G 基础系统 | 否 | 否 | 词法作用域Scheme/Lisp编译器与栈式字节码虚拟机，支持闭包Upvalue、尾调用优化TCO（十万层互递归常数栈）、显式灰栈标记-清除GC与反汇编器 |

## 实质差异备选池（6 项）

1. **B1 · `acoustic-room-modes-sim`**（F 工程科研）：2D 声学房间简正模式与吸声材料布置 Helmholtz 求解器，对比矩形/非平行墙面驻波抑制。
2. **B2 · `git-bisect-flake-lab`**（C 实用工具）：针对间歇性测试（flaky tests）的贝叶斯概率二分定位器 CLI，解决传统 `git bisect` 在 20% 假阴性下的误判。
3. **B3 · `origami-crease-kinematics`**（D 创作工具）：基于 Miura-ori 刚性折纸运动学约束的参数化折痕生成器与 SVG 激光切割导出器。
4. **B4 · `thermal-glider-soaring`**（B 完整游戏）：基于动态热气流柱与滑翔机极曲线的越野竞速策略游戏。
5. **B5 · `c-subset-ssa-opt`**（G 基础系统）：微型类 C 语言到 SSA 中间表示的常量传播、死代码消除与图着色寄存器分配可视化编译器。
6. **B6 · `reaction-diffusion-ceramic`**（A 视觉交互）：Gray-Scott 反应扩散釉面纹理实时 WebGL/Canvas 实验室，支持多区域参数画笔与无缝平铺贴图导出。
