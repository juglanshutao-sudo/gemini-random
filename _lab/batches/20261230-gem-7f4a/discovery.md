# 批次 20261230-gem-7f4a 选题发现与候选池

- 批次号：`20261230-gem-7f4a`（短标识 `gem7f4a`）
- 工作分支：`batch/20261230-gem-7f4a`
- 覆盖类别：A（2）、B（2）、C（3）、D（2）、E（2）、F（3）、G（2），共 7 类 16 项
- 探索研发配额（4 项）：`P11`、`P12`、`P13`、`P15`
- 真实需求证据配额（5 项）：`P05`、`P06`、`P07`、`P08`、`P10`（覆盖全部 C 类实用软件）

## 拟立项 16 项清单

| 槽位 | 名称 | 类别 | 配额 | 核心机制 |
| --- | --- | --- | --- | --- |
| P01 | Chronos Caustics | A (视觉与交互作品) | 常规创作 | Snell's law + Fresnel reflectance multi-bounce photon ray-tracing with Cauchy chromatic dispersion and progressive accumulation buffer. |
| P02 | Polyrhythm Pendulum Loom | A (视觉与交互作品) | 常规创作 | 4th-order Runge-Kutta (RK4) coupled nonlinear ODE integrator driving Web Audio API FM/Karplus-Strong voices on zero-crossings and Canvas phase-space ribbons. |
| P03 | Tectonic Relay | B (完整游戏) | 常规创作 | Deterministic grid-plate advection engine with toroidal/fault shear shifts, graph-connectivity power propagation, BFS solvability verifier, undo stack, and level editor. |
| P04 | Echo Cartographer | B (完整游戏) | 常规创作 | 2D ray-cast multi-bounce acoustic wave propagation with wall material absorption (stone/crystal/moss), memory-fade fog-of-war, predator auditory localization AI, and procedural cavern generation. |
| P05 | DiffScope | C (实用独立软件) | 真实需求 | AST-normalized recursive structural diff with heuristic key-rename similarity matching, OpenAPI/JSON-Schema compatibility rules, and self-contained HTML report renderer. |
| P06 | ChronicleSQL | C (实用独立软件) | 真实需求 | SQLite sqlite_master & PRAGMA introspection engine, 12-step table-rebuild migration synthesizer, EXPLAIN QUERY PLAN tree parser + full-table-scan index advisor, and local web/HTML dashboard. |
| P07 | LogPulse | C (实用独立软件) | 真实需求 | Streaming parser + Drain-inspired fixed-depth prefix tree log template miner + rolling-window MAD/z-score anomaly detector + self-contained interactive timeline HTML report. |
| P08 | Bezier Foundry | D (创作工具) | 真实需求 | Exact cubic Bezier de Casteljau subdivision, analytic curvature k(t) comb renderer, master-to-master linear/cubic interpolation, and clean SVG path/glyph exporter. |
| P09 | NodeGraph Shader Bench | D (创作工具) | 常规创作 | Topological DAG evaluator with cycle detection, tileable 2D Perlin/Simplex/Voronoi/FBM kernels, Sobel normal-map derivation, GLSL code emitter, and Canvas2D live renderer. |
| P10 | ClaimTracer | E (AI 工作流应用) | 真实需求 | Sentence/claim splitter, hybrid BM25 + sublinear TF-IDF retrieval with numeric/entity consistency checks, calibrated support scoring (Supported / Partial / Contradicted / Unsupported), and interactive HTML evidence-diff viewer. |
| P11 | AdaptiveChunk Lab | E (AI 工作流应用) | 探索研发 | Controlled evaluation harness comparing 4 chunkers (Fixed-Window, Sliding-Overlap, Semantic-Cosine-Boundary, Structure-Aware Hierarchical) on Recall@k, MRR, NDCG@5, and index overhead with paired bootstrap CIs. |
| P12 | Gray-Scott Bifurcation Atlas | F (工程与科研) | 探索研发 | Vectorized 2D Gray-Scott reaction-diffusion solver (Euler & Heun/RK2), 2D FFT radial spectral entropy classifier, adaptive quadtree boundary refinement, and interactive HTML phase-space atlas. |
| P13 | Swarm MPC Arena | F (工程与科研) | 探索研发 | Continuous-time 2D holonomic/unicycle kinematic simulator with Gaussian observation noise, 3 decentralized planners (APF, RVO/ORCA-lite, Sampling-MPC), statistical benchmark harness, and interactive Canvas replay viewer. |
| P14 | Orbital Transfer Studio | F (工程与科研) | 常规创作 | Newtonian N-body integrator (RK4 & symplectic Velocity-Verlet), analytic Hohmann/bi-elliptic/Vis-Viva solver, porkchop/phase-angle transfer calculator, and real-time Canvas orbital telemetry studio. |
| P15 | LSM-KV Lab | G (基础系统) | 探索研发 | Durable disk-backed LSM-tree in Python with binary WAL crash recovery, sorted SSTable blocks + sparse index + Bloom filters, pluggable Tiered vs. Leveled compaction, and workload benchmark suite. |
| P16 | MiniVM Time-Travel Debugger | G (基础系统) | 常规创作 | Recursive-descent lexer/parser/AST compiler -> compact stack bytecode -> deterministic VM with copy-on-write state history snapshots -> interactive web debugger UI + CLI runner. |

## 差异化备选池（6 项）

| 编号 | 类别 | 备选名称 | 差异化构想 |
| --- | --- | --- | --- |
| B01 | A | Reaction-Sound Cymatics Plate | Chladni plate eigenmode audio-visual synthesizer |
| B02 | B | Signal-Grid Railroad Dispatch | Real-time railway signaling and timetable deadlock puzzle |
| B03 | C | CronGuard Local | Cron expression simulator, overlap auditor, and DST edge-case tester |
| B04 | D | Isometric Tilekit Studio | Parametric isometric voxel/pixel tilemap editor with auto-tiling export |
| B05 | F | PID-Tune Inverted Pendulum Lab | Exploratory PID vs. LQR vs. MPC disturbance-rejection control study |
| B06 | G | TinyRay Software Rasterizer | From-scratch C++ software 3D rasterizer with PBR shading and BVH |
