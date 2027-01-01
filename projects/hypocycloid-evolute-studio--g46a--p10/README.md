# 内摆线与渐屈线解析几何交互工作室 (Deltoid / Astroid / Rational p/q)

- **Batch / Slot**: `20270101-g46a` / `P10`
- **Category**: `A` | **Exploration**: `False` | **Real-Demand**: `False`
- **Entry Point**: `web/index.html`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

解析计算任意有理比 $k=p/q$ 内摆线（三尖瓣线、星形线、Tusi 偶线等）的精确弧长、简单闭曲线面积与缩放渐屈线（Evolute），并提供自适应缩放与 HiDPI Canvas 交互工作室。

## Core Mechanism & Verified V2 Results

Python 核心精确验证闭合弧长 $8r(p_r-q_r)$ 与简单面积 $\pi(R-r)(R-2r)$ 并与数值折线积分核对；V2 采纳 R5 建议移除硬编码 0.55 渐屈线缩放，改为依据 $k/(k-2)$ 自动适配画布视野、显式标注 $k\le 2$ 退化渐屈线并支持 `devicePixelRatio` HiDPI 渲染。

## Reference Projects & Gap Analysis

- https://github.com/desmosinc/desmos
- https://github.com/geogebra/geogebra
- https://github.com/3b1b/manim

**Gap Analysis**: 相较 Desmos/GeoGebra 通用几何画板，本项目专注内摆线与渐屈线共形缩放关系与解析公式实时核对，未提供 SVG 矢量导出与切圆滚动动画录制。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R5 Interactive Studios & Systems QA)
- **Review Summary**: R5 指出硬编码 0.55 渐屈线缩放导致脱节与裁切、k<=2 无提示、缺 HiDPI 适配及非简单曲线测试不足。V2 全部修复并通过 3/3 单测与 `node --check`。
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
