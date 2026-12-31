# 阴阳 (Yin-Yang) 双色连通性约束求解与交互益智工作台

- **批次 / 槽位**: `20261231-g38b` / `P11`
- **分类**: `B` | **探索研发**: `False` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 简介
支持双色单连通性与无 2×2 同色块约束的 Yin-Yang 纸笔谜题求解器与 HTML5 Canvas 交互工作台，内置回溯剪枝求解、合法性校验与多尺寸可玩谜题。

## 核心机制与 V2 整改实测
V2 响应 R5 评审，修复 web/app.js 越界点击崩溃、补齐 CSS 缩放坐标映射与 #status 状态反馈，并修复 verify_solution 对全单色/空盘面/违背初始线索的假阳性漏洞。

## 参照项目与差距分析
- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/numpy/numpy

**差距分析**: pzprjs 侧重前端手玩而缺少独立可复用的 Python 连通性剪枝求解与严格解验证器；本作品同时提供离线求解内核与轻量交互盘面。

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R5 Functional & Code QA)
- **视觉检查**: `blocked_by_sandbox_chromium_zygote`
- **结论**: R5 发现 Canvas 越界点击报错、CSS 缩放下点击坐标偏移、#status 未更新以及 verify_solution 放行全单色和违背线索的盘面。V2 全部修复并通过单测与 node --check 复验。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
