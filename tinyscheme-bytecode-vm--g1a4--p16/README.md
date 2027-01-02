# P16 · TinyScheme Bytecode VM (`tinyscheme-bytecode-vm--g1a4--p16`)

> 批次 `20261230-g1a4` · 类别：**G 基础系统** · 当前阶段：**V1**

## 核心能力与参照
- 参照 [Crafting Interpreters (`clox`)](https://github.com/munificent/craftinginterpreters)、[mal](https://github.com/kanaka/mal) 与 [chibi-scheme](https://github.com/ashinn/chibi-scheme)。
- 词法作用域 Scheme 编译器 + 栈式字节码 VM：实测 **100,000 层互尾递归**（`even?`/`odd?`）维持 `max_frame_depth <= 3`（常数栈帧），采用显式灰栈迭代 Mark-and-Sweep GC 并通过每分配触发的压力 GC（`--stress-gc`）测试。
