# 四摆阻尼谐振绘仪与旋转画台艺术织布机 (Harmonograph)

- **批次 / 槽位**: `20261230-g13s` / `P12`
- **类别 / 标签**: `B` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

高精度四摆阻尼谐振绘仪（Harmonograph）与旋转画台（Rotary Turntable）生成艺术工作室，支持独立频率、阻尼、相位与转台角速度调节、实时动态笔迹绘制与自适应画布缩放，并提供 Python 参数曲线与 SVG 导出内核。

## 核心机制

将传统 X/Y 四摆指数衰减简谐合成扩展为叠加旋转坐标系 $R(\omega_r t)$ 的完整物理绘仪模型，通过实时包围盒自动缩放与增量动画笔迹渲染呈现细腻的 Lissajous 织锦纹理。

## V2–V3 实测结果与验收结论

全部 V2 阻尼谐振数学与旋转画台单元测试 PASS：验证旋转画台等距旋转不变性、相位偏移对称性、指数阻尼能量衰减与 SVG 路径输出合法性（浏览器截图受容器 zygote 限制如实标记）。

## V2 独立对抗评审整改摘要

- 新增旋转画台（rotary turntable `rot_freq`）物理模型与全通道相位滑块控制，突破纯静态平面 Lissajous 局限。
- 在交互界面加入动态渐进笔迹动画（animated pen trace）与基于最大振幅的自适应画布缩放，避免高振幅裁切。

## 参考项目与文献

- https://ucscphysicsdemo.sites.ucsc.edu/harmonograph/
- https://pubs.aip.org/aapt/pte/article/59/1/62/1017144/Further-Understanding-for-Lissajous-Figures
- https://eliasl.com/Papers/Lissajous%20Curves.pdf
- https://github.com/alex-page/harmonograph.art
- https://github.com/jamshedhossan9/harmonograph
