# Gemini Random 自主研发实验室 — 第 96 批（`20270101-gem-96t2`）验收报告

- **批次号**：`20270101-gem-96t2`（标签 `gem96t2`，工作分支 `batch/20270101-gem-96t2`）
- **完成时间**：`2027-01-01T21:40:00+09:00`
- **配额达标**：16/16 全新项目（与历史 1,520 个项目零重叠）、4 个探索研发项目（每项 3 名独立评审 + 12 种子配对 $t$ 检验）、5 个真实需求项目、每项目 ≥ 3 条真实权威参照、累计 24 人次独立子智能体评审。
- **环境边界声明**：本批次 16 项工程自测、Node VM 数学/XSS 验证、4 项 12 种子探索实验及 PNG 图表视觉检查均已在沙盒中真实执行通过；由于沙盒无 Headless Chromium，纯前端页面以 Node VM 核验核心数学与安全引擎；由于沙盒无 GitHub 写入凭据（PAT/SSH），已在本地完成 `--no-ff` 合并至 `main` 并提供完整 Git Bundle 供本地同步。

## 16 项全新作品总览

| 槽位 | 项目 ID | 名称 | 类型与评审 | 官方结论 | 状态 |
| --- | --- | --- | --- | --- | --- |
| P01 | `radiodrome-pursuit-curve-studio--gem96t2--p01` | Radiodrome (Bouguer 1732) 追逐曲线微分几何交互工作室 | 常规项目 (1 评审) | — | V3 已完成 |
| P02 | `diacaustic-refraction-envelope-studio--gem96t2--p02` | Diacaustic 折射焦散包络线几何光学交互工作室 | 常规项目 (1 评审) | — | V3 已完成 |
| P03 | `simpleloop-4x4-hamiltonian-loop-puzzle-lab--gem96t2--p03` | Simple Loop 4×4 哈密顿单回路逻辑谜题实验室 | 常规项目 (1 评审) | — | V3 已完成 |
| P04 | `tairupeinto-4x4-tile-paint-puzzle-lab--gem96t2--p04` | Tairupeinto (Tilepaint) 4×4 区域整块涂黑逻辑谜题实验室 | 常规项目 (1 评审) | — | V3 已完成 |
| P05 | `homepage-yaml-dashboard-sec-auditor--gem96t2--p05` | Homepage (settings.yaml / .env) 自托管仪表盘离线安全审计器 | 真实需求 (1 评审) | — | V3 已完成 |
| P06 | `glances-conf-monitor-sec-auditor--gem96t2--p06` | Glances (glances.conf) 系统监控服务离线安全配置审计器 | 真实需求 (1 评审) | — | V3 已完成 |
| P07 | `focalboard-json-kanban-sec-auditor--gem96t2--p07` | Focalboard (config.json) 自托管看板离线安全配置审计器 | 真实需求 (1 评审) | — | V3 已完成 |
| P08 | `rfc7800-jwt-cnf-pop-sec-debugger--gem96t2--p08` | RFC 7800 JWT Proof-of-Possession (cnf) 离线安全调试器 | 真实需求 (1 评审) | — | V3 已完成 |
| P09 | `coupled-logistic-map-chaos-lab--gem96t2--p09` | Coupled Logistic Map (Kaneko 1984) 耦合混沌映射与 Lyapunov 谱实验室 | 常规项目 (1 评审) | — | V3 已完成 |
| P10 | `donetick-yaml-chore-sec-auditor--gem96t2--p10` | Donetick (selfhosted.yaml) 自托管家务协作平台离线安全审计器 | 真实需求 (1 评审) | — | V3 已完成 |
| P11 | `benjamini-hochberg-vs-bonferroni-holm-unadjusted-fdr-lab--gem96t2--p11` | Benjamini-Hochberg (FDR) vs Bonferroni / Holm / 未校正多重检验 12 种子对照实验 | 探索研发 (3 评审) | 有条件成立 | V3 已完成 |
| P12 | `sprt-wald-vs-fixed-sample-group-seq-abtest-lab--gem96t2--p12` | 双样本 Wald SPRT vs 固定样本 / Pocock / O'Brien-Fleming 序贯 A/B 测试 12 种子对照实验 | 探索研发 (3 评审) | 成立 | V3 已完成 |
| P13 | `control-variate-vs-antithetic-naive-mc-integration-lab--gem96t2--p13` | 控制变量法 (Control Variate) vs 对偶变量 / 分层采样 / 朴素蒙特卡洛积分 12 种子对照实验 | 探索研发 (3 评审) | 有条件成立 | V3 已完成 |
| P14 | `gauss-iterated-map-chaos-lab--gem96t2--p14` | Gauss Iterated Map (Mouse Map) 高斯迭代映射分岔与 Lyapunov 指数实验室 | 常规项目 (1 评审) | — | V3 已完成 |
| P15 | `frequent-directions-vs-random-proj-colsample-exact-svd-lab--gem96t2--p15` | Frequent Directions 流式矩阵素描 vs 高斯随机投影 / 行采样 / 精确 SVD 12 种子对照实验 | 探索研发 (3 评审) | 成立 | V3 已完成 |
| P16 | `or-set-crdt-distributed-state-engine--gem96t2--p16` | Observed-Remove Set (OR-Set) 无冲突复制数据类型 (CRDT) 分布式状态同步引擎 | 常规项目 (1 评审) | — | V3 已完成 |

## 4 项探索研发项目关键复验结果（12 种子 · df=11 · t_crit=2.201）

1. **P11（Benjamini-Hochberg FDR 多重检验）— `有条件成立`**：独立检验下 BH-FDR 功效 `0.453` 显著优于 Holm（`0.136`, $t=72.43$），实证 FDR `0.0415`（PRDS 块相关 $ho=0.6$ 下 `0.0411`）；但实证 FWER 高达 `0.775` / `0.519`，不适用于零误报合规场景。
2. **P12（真双样本 McNemar-Wald SPRT 序贯 A/B 测试）— `成立`**：V3 彻底修正 V1 单样本退化缺陷后，共享 CRN 流下双样本 Wald-SPRT 的 $H_1$ 平均样本量 `1594.5±62.9` 较固定样本（`2581`）节省 `38.2%`（$t=52.03$），优于 OBF-5（`1809.5`, $t=10.71$），功效 `0.9187`、一类错误 `0.0453`。
3. **P13（蒙特卡洛控制变量法方差缩减）— `有条件成立`**：平滑函数 $\exp(x)\cos(\pi x/4)$ 上线性控制变量法实现 `192.73x` VRF（分层采样 `388.90x`）；高频振荡函数 $\exp(x)\cos(6\pi x)$ 上线性相关破裂，控制变量法 VRF 降至 `0.96x`、对偶变量因偶对称正相关降至 `0.52x`，而 20 层分层采样仍维持 `12.25x`。
4. **P15（Frequent Directions 流式矩阵素描）— `成立`**：V3 按 Liberty (2013) 标准阈值 $\delta=\sigma_{\ell+1}^2$ 复验，600×48 幂律矩阵（$\ell=16$）归一化谱协方差误差 `0.021435`，较 Gaussian-RP（`0.213198`, $t=10.09$）降低 `89.9%`，同时如实披露 $2\ell$ 工作缓冲及小矩阵场景下相对 Exact-SVD 的耗时权衡。

## V3 重点评审修复清单

- **P01**：替换奇异积分变换为 $u=s^{2k/(k-1)}$，消除 $k<2$ 发散（$k\in[1.2,4.0]$ 相对误差 $\le 8.13	imes 10^{-11}$）。
- **P07**：以 `urlparse.password` 替换宽泛正则，彻底消除无密码 DSN 端口 `:5432` 误报，并修复域名子串绕过与 JSON 日志解析。
- **P08**：对 `findingsBox` 渲染全量 `escHtml()` 转义消除 DOM XSS，替换废弃 `escape`/`unescape`，扩展 SSRF 私网段与 `exp<=iat` 校验。
- **P09**：将默认参数由周期同步态修正为已验证超混沌态 $r=3.96,arepsilon=0.08$（$\lambda_1=+0.41350,\lambda_2=+0.32374$）。
- **P12**：重构为共享 CRN 流的真双样本不一致对 McNemar-Wald SPRT，新增 SD 误差棒并消除右图图例遮挡。
- **P16**：补全 `delta_add`/`delta_remove`/`merge_delta` 接口，升级为 `(adds, tombstones)` 完整内部状态半格律验证。
