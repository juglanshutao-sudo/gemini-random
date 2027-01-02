# Gemini Random 自主研发实验室 · 批次交付报告 (`20261230-g1a4`)

- **目标仓库**：`juglanshutao-sudo/gemini-random`（私有，独立于 `codex-random`）
- **批次号**：`20261230-g1a4`（短码 `g1a4`）
- **开发分支**：`batch/20261230-g1a4`（已本地无冲突 `--no-ff` 合并至 `main`）
- **协同登记分支**：`lab/coordination`（`registry/20261230-g1a4/P01.json`–`P16.json`，当前标记 `coordination_pending`，待具备远端凭据后推送）
- **完成进度**：**16 / 16 项全部完成 V0–V3 迭代、独立子智能体评审整改与全量自动化测试通过（16/16 PASS）**

## 1. 配额与硬门槛核对
| 指标 | 要求 | 本批次实测 | 状态 |
| --- | --- | --- | --- |
| 全新独立作品数 | 16 项 | 16 项（`P01`–`P16`，与 `codex-random` 零重复） | 达标 |
| 探索研发项目 | ≥ 4 项（每项 ≥ 3 名独立评审） | **4 项**（`P01`–`P04`，每项均经 3 名独立子智能体对抗评审并完成 V2 整改） | 达标 |
| 真实需求实用软件 | ≥ 4 项（含公开可核验需求证据） | **5 项**（`P05`–`P09`，均附 2023–2026 GitHub Issue/Discussion 实证链接） | 达标 |
| 普通项目独立评审 | 每项 ≥ 1 名独立评审 | `P05`–`P16` 全部 12 项均经独立子智能体代码与机制对抗评审并完成 V2 修复 | 达标 |
| 优秀参照研究 | 每项 ≥ 3 个真实参照 | 16 × 3 = 48 个真实参照项目与差距对照 | 达标 |
| 自动化回归测试 | 全部真实运行通过 | 12 个 Python `unittest` + 4 个 Node.js 引擎测试 **16/16 PASS** | 达标 |
| 图像视觉实查 | 检查生成的图表与渲染图 | `P01`–`P04` 全部实验图 + `P15` 三维软光栅图均实查并修复了 P15 UV 接缝条纹与 P04 域外遮罩 | 达标 |

## 2. 诚实记录的环境限制（不可虚构）
1. **GitHub 远端创建与推送受限**：当前沙箱无 `gh` CLI、无 `~/.ssh` 密钥、无 `GITHUB_TOKEN`/`GH_TOKEN`，无法直接访问或创建私有仓库 `juglanshutao-sudo/gemini-random`。所有分支（`main`、`batch/20261230-g1a4`、`lab/coordination`）已完整提交于本地 Git 仓库，并打包为可下载的 `.bundle` 与 `.tar.gz` 交付给用户，附一键推送命令。
2. **无头 Chromium 浏览器截图受限**：容器内 `chromium --headless --screenshot` 因 seccomp/zygote IPC 限制失败。因此 `P10`–`P13`（及 `P01/app.html`）的 HTML5 交互界面如实标注 `browser_visual_review: "blocked_by_sandbox_chromium_zygote"`，未伪造浏览器截图；其核心 JS 引擎均已通过 Node.js 自动化测试验证。

## 3. 16 项作品总账本与 V2 关键整改
| 槽位 | 作品目录 | 类别 | 标签 | 独立评审 | V2–V3 关键整改与实测亮点 |
| --- | --- | --- | --- | --- | --- |
| P01 | `symplectic-pendulum-bench--g1a4--p01` | F 科研 | 探索研发 | 3 名 | 修复 FSAL Verlet NFE 计数与 Hermite 庞加莱截面；双摆 T=400 实证隐式中点法在 dt=0.02/0.04 分别以 1.94x/9.1x 反超 RK4 |
| P02 | `lora-rank-spectral-probe--g1a4--p02` | E/F AI科研 | 探索研发 | 3 名 | 消除测试集 LR 泄漏（严格 train/val/test）；r=8 参数严格对齐；补齐 PiSSA 与满秩反例；5 种子下 Spectral-LoRA 收敛快 1.59x（抗遗忘假设诚实反驳） |
| P03 | `lsh-vs-hnsw-recall-lab--g1a4--p03` | G/F 系统科研 | 探索研发 | 3 名 | 补齐 HNSW 算法 4 多样性剪枝与 LSH/PQ 完整帕累托扫描；多岛消融实证 Alg.4 将 Recall@10 从 0.577 提至 0.996（+41.9pp） |
| P04 | `adaptive-mesh-heat-fdm--g1a4--p04` | F 工程科研 | 探索研发 | 3 名 | 修复非因果 T_end 边界插值改为因果时空历史插值；尖锐热点（σ=0.02）下因果 AMR 以 18.4% DoFs 达 0.12% 误差，全面帕累托占优均匀网格 |
| P05 | `envguard-dotenv-linter--g1a4--p05` | C 实用工具 | 真实需求 | 1 名 | 状态机修复双引号行内 `#` 注释误判；补齐保留 `export` 与多行值的幂等重写器 |
| P06 | `srt-shift-qc-studio--g1a4--p06` | C 实用工具 | 真实需求 | 1 名 | CLI 接入 `--anchor1`/`--anchor2` 双锚点漂移修复；支持无小时 VTT 与负时间字幕丢弃 |
| P07 | `sqlite-schema-diff-migrator--g1a4--p07` | C 实用工具 | 真实需求 | 1 名 | 12 步重建保留表触发器、`quote_ident` 安全转义、WAL 安全 `sqlite3.backup()` 干跑 |
| P08 | `csv-drift-profiler--g1a4--p08` | C 实用工具 | 真实需求 | 1 名 | 修复常数列分位塌陷对称性及平滑后概率重归一化 |
| P09 | `cron-clash-planner--g1a4--p09` | C 实用工具 | 真实需求 | 1 名 | 修复最小偏移优化器仅查 00 时的 Bug（改为按真实触发小时全扫描）；支持 `dow=7` 与 `n/step` |
| P10 | `tidal-lock-orbital-tug--g1a4--p10` | A 游戏 | 物理模拟 | 1 名 | 修复系绳动量守恒对称冲量、燃料上限拖拽矢量钳位与抛物线奇点保护 |
| P11 | `signal-circuit-triage--g1a4--p11` | A 游戏 | 电路解谜 | 1 名 | 补齐 CH2 琥珀色健康参考波形叠加对比与无回绕触发窗口 |
| P12 | `polytempo-pendulum-loom--g1a4--p12` | B 视听艺术 | 生成艺术 | 1 名 | Kuramoto 振子由欧拉升级为 RK4 + `[0, 2π)` 相位折叠 |
| P13 | `bezier-font-foundry--g1a4--p13` | D 创作工具 | 矢量造字 | 1 名 | 接通水平对称镜像编辑、尖点曲率保护、`HistoryStack` 上限与 `window.onpointerup` |
| P14 | `local-rag-citation-workbench--g1a4--p14` | E AI工具 | 证据核验 | 1 名 | 修复 FTS5 中文单字与小数截断、修复 `%` 捕获与否定极性冲突检测 |
| P15 | `rasterforge-3d-cpu--g1a4--p15` | G 基础系统 | 图形学 | 1 名 | 修复环面双轴 UV 接缝条纹（视觉复核彻底消除）并加入近平面剔除保护 |
| P16 | `tinyscheme-bytecode-vm--g1a4--p16` | G 基础系统 | 编译器VM | 1 名 | 自适应 `2x` 存活对象 GC 阈值消除 O(N^2) 抖动，补齐严格实参数量检查与语法错误保护 |

## 4. 一键恢复与推送至 GitHub 私有仓库命令
在本地具备 GitHub 凭据的终端执行：
```bash
# 1. 创建私有仓库 juglanshutao-sudo/gemini-random（若尚未创建）
gh repo create juglanshutao-sudo/gemini-random --private

# 2. 从交付的 git bundle 克隆完整三分支历史
git clone gemini-random--20261230-g1a4.bundle gemini-random
cd gemini-random
git remote set-url origin https://github.com/juglanshutao-sudo/gemini-random.git

# 3. 推送 main、批次开发分支与协同登记分支（严禁 force push）
git push -u origin main
git push -u origin batch/20261230-g1a4
git push -u origin lab/coordination
```
