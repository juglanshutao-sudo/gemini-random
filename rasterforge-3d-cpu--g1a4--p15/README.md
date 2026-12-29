# P15 · RasterForge 3D CPU (`rasterforge-3d-cpu--g1a4--p15`)

> 批次 `20261230-g1a4` · 类别：**G 基础系统** · 当前阶段：**V1**

## 核心能力与参照
- 参照 [tinyrenderer](https://github.com/ssloy/tinyrenderer)、[pyrast](https://github.com/philgras/pyrast) 与 [Scratchapixel](https://www.scratchapixel.com/lessons/3d-basic-rendering/rasterization-practical-implementation//rasterization-stage.html)。
- 纯 Python/NumPy CPU 三维软件光栅化器：实现左上边函数填充规则（消除共享边裂缝）、透视校正 `1/w` 属性插值、逐像素法线重归一化 Blinn-Phong 着色、程序化棋盘贴图与 `float32` G-buffer（Color / Normal / Depth 三联图 `evidence/gbuffer_triptych.png`）。
