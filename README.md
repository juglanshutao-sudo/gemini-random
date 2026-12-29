# Gemini Random 自主研发实验室

独立运行的自主研发实验室仓库（不属于 Codex Random）。遵循《Gemini 自主研发实验室项目说明书 v1》执行 V0–V3 实质迭代、独立评审、真实测试复验与确定性目录交付。

## 批次 `20261230-gem-7f4a` 完成总览（16 / 16 已完成）

- **交付规模**：16 个全新独立项目（覆盖 A–G 全类别，全部完成 V0–V3 迭代与独立 V2 评审修复）
- **硬配额核验**：探索研发项目 **4 项**（P11/P12/P13/P15，每项 ≥ 3 名独立评审）；真实需求证据项目 **5 项**（P05/P06/P07/P08/P10）；每项均含 ≥ 3 个真实参照研究
- **仓库合规校验**：`python3 _lab/scripts/validate_repo.py` → `Validated 16 projects: 0 errors.`
- **作品目录**：见 `_lab/catalog/index.html` 与 `_lab/catalog/catalog.json`
- **批次总报告**：见 `_lab/batches/20261230-gem-7f4a/report.md` 与 `ledger.json`

## 16 项作品目录

| 槽位 | 作品名 | 类别 | 特色 | 入口 |
|---|---|---|---|---|
| P01 | Chronos Caustics | A 视觉交互 | 2D 光谱 Snell/Fresnel 焦散光学台 (ACES) | `chronos-caustics--gem7f4a--p01/index.html` |
| P02 | Polyrhythm Pendulum Loom | A 视觉交互 | 耦合 RK4 摆相空间织机 + Web Audio FM + WAV 导出 | `polyrhythm-pendulum-loom--gem7f4a--p02/index.html` |
| P03 | Tectonic Relay | B 游戏体验 | 板块剪切回合制战术解谜（10 关 + BFS 校验） | `tectonic-relay--gem7f4a--p03/index.html` |
| P04 | Echo Cartographer | B 游戏体验 | 2D 声呐反射潜行 Roguelite（5 层通关） | `echo-cartographer--gem7f4a--p04/index.html` |
| P05 | DiffScope | C 实用软件 [需求] | JSON/OpenAPI/CSV/SQLite 语义 Diff 与破坏性变更审计 | `diffscope-cli--gem7f4a--p05/diffscope.py` |
| P06 | ChronicleSQL | C 实用软件 [需求] | SQLite 12 步安全迁移合成 + EQP 索引顾问 | `chronicle-sqlite--gem7f4a--p06/chronicle_sql.py` |
| P07 | LogPulse | C 实用软件 [需求] | Drain-lite 日志聚类 + MAD/p95 突增诊断 CLI | `logpulse-triage--gem7f4a--p07/logpulse.py` |
| P08 | Bezier Foundry | D 创作工具 [需求] | 参数化三次贝塞尔字形编辑器 + 解析曲率梳 κ(t) | `bezier-foundry--gem7f4a--p08/index.html` |
| P09 | NodeGraph Shader Bench | D 创作工具 | 无缝平铺 PBR 纹理台 + Sobel 法线 + 完整 GLSL 导出 | `shader-node-bench--gem7f4a--p09/index.html` |
| P10 | ClaimTracer | E AI 实验 [需求] | 本地可验证 RAG 声明级引用审计 + 数值/否定矛盾检测 | `claim-tracer--gem7f4a--p10/claim_tracer.py` |
| P11 | AdaptiveChunk Lab | E 探索研发 #1 | 异构技术文档 4 策略分块基准（`仅部分获得支持`） | `adaptive-chunk-lab--gem7f4a--p11/adaptive_chunk_lab.py` |
| P12 | Gray-Scott Bifurcation Atlas | F 探索研发 #2 | Gray-Scott 反应扩散相界与 CFL 稳定性研究（`仅部分获得支持`） | `gray-scott-bifurcation--gem7f4a--p12/gray_scott_lab.py` |
| P13 | Swarm MPC Arena | F 探索研发 #3 | APF vs RVO-lite vs Sampling-MPC 避障基准（`仅部分获得支持`） | `swarm-mpc-arena--gem7f4a--p13/swarm_mpc_arena.py` |
| P14 | Orbital Transfer Studio | F 工程科研 | 2D N-体/拼接圆锥轨道转移台 + 辛积分验证 | `orbital-transfer-studio--gem7f4a--p14/index.html` |
| P15 | LSM-KV Lab | G 探索研发 #4 | 从零实现 LSM-Tree KV 存储引擎与压缩对比（`仅部分获得支持`） | `lsm-kv-lab--gem7f4a--p15/lsm_kv.py` |
| P16 | MiniVM Time-Travel Debugger | G 基础系统 | MiniLang 编译器 + 可逆时间旅行字节码虚拟机 | `minivm-debugger--gem7f4a--p16/minivm.py` |
