# P05 · EnvGuard Dotenv Linter (`envguard-dotenv-linter--g1a4--p05`)

> 批次 `20261230-g1a4` · 类别：**C 实用独立软件** · 标签：**真实需求** · 当前阶段：**V1**

## 1. 真实需求证据
- [`dotenv-linter#966`](https://github.com/dotenv-linter/dotenv-linter/issues/966) (2026-10-04)：自动修复丢弃 `export` 前缀导致 shell `source .env` 失败。
- [`dotenv-linter#442`](https://github.com/dotenv-linter/dotenv-linter/issues/442) (2021-09-29)：多行双引号值（如 JSON/PEM）被误报语法错误。
- [Qiita 实务复盘](https://qiita.com/YushiYamamoto/items/2fa1709674e683beb1bd) (2026-10-11)：`NEXT_PUBLIC_` 客户端前缀误暴露服务端密钥、`.env.example` 与源码漂移。

## 2. 优秀参照与差距
| 参照项目 | 链接 | 借鉴能力 | EnvGuard 补齐的差距 |
| --- | --- | --- | --- |
| dotenv-linter | https://github.com/dotenv-linter/dotenv-linter | 重复键/语法校验与 `--fix` 体验 | 保留 `export`、支持多行引号、内置密钥与 SARIF 2.1.0 |
| gitleaks | https://github.com/gitleaks/gitleaks | 规则+香农熵密钥识别与 SARIF 输出 | 零依赖单文件 Python CLI，兼顾 `.env`↔`.env.example` 漂移 |
| env-drift | https://github.com/tirthkparikh/env-drift | 源码 `os.environ`/`process.env` 交叉核验 | 统一输出 SARIF 2.1.0 供 GitHub Code Scanning 接入 |

## 3. 运行与验证
```bash
python3 src/envguard.py samples --format text
python3 src/envguard.py samples --format sarif --out evidence/sample_report.sarif.json
python3 -m unittest tests/test_envguard.py -v
```
