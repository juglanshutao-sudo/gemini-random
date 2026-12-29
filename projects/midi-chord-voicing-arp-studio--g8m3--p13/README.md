# MIDI Chord Voicing & Arpeggiator Studio

- **批次 / 槽位**: `20261230-g8m3` / `P13`
- **类别 / 标签**: `D` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive chord progression voice-leading optimizer and Standard MIDI File (.mid) binary exporter with arpeggiator patterns.

## 核心机制

Symmetric nearest-voice distance cost for unequal chord sizes, unsigned >>> 7 VLQ encoder with 0x0fffffff cap, bpm/ppq validation, and dynamic octave range selection.

## V2–V3 实测结果与验收结论

All Node ESM voice-leading and SMF binary encoding tests pass including unequal chord cardinalities and large VLQ deltas.

## V2 独立对抗评审整改摘要

- Implemented symmetric nearest-voice cost for unequal chord sizes and dynamic octave range bounds.
- Fixed VLQ encoding to use unsigned >>> 7 with 0x0fffffff cap and added bpm/ppq bounds checks.

## 参考项目与文献

- https://github.com/tonaljs/tonal
- https://github.com/grimmdude/MidiWriterJS
- https://github.com/metayeti/MIDIFileWriter.js/
- https://github.com/Tonejs/Midi
