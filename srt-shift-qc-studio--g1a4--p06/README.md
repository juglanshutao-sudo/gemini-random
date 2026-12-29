# P06 · SRT Shift & QC Studio (`srt-shift-qc-studio--g1a4--p06`)

> 批次 `20261230-g1a4` · 类别：**C/D 实用与创作软件** · 标签：**真实需求** · 当前阶段：**V1**

## 1. 真实需求证据
- [`SubtitleEdit#7560`](https://github.com/SubtitleEdit/subtitleedit/issues/7560) (2023-10-25)：0ms/-1ms 字幕重叠导致 YouTube 导入异常。
- [`ffsubsync#238`](https://github.com/smacke/ffsubsync/issues/238) (2026-09-15)：自动对齐在强制字幕轨上静默返回 exit 0 且缺少 CPS/重叠质检门禁。

## 2. 优秀参照
- [SubtitleEdit](https://github.com/subtitleedit/subtitleedit)、[ffsubsync](https://github.com/smacke/ffsubsync)、[alass](https://github.com/kaegi/alass)。补齐零安装浏览器工作室 + CI 退出码质检 + 40ms 安全间隔自动修复。

## 3. 运行与验证
```bash
python3 src/srt_qc.py samples/drifted_demo.srt --fps-from 23.976 --fps-to 25.0 --fix-overlaps --out evidence/fixed_demo.srt
python3 -m unittest tests/test_srt_qc.py -v
```
