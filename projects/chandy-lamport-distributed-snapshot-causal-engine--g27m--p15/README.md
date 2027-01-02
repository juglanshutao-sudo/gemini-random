# Chandy-Lamport Distributed Global Snapshot & Causal Consistency Engine

- **Batch / Slot**: `20261231-g27m` / `P15`
- **Domain**: `G` | **Exploration R&D**: `False` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/chandy_lamport.py`

## 1. Overview & Core Mechanism
Discrete-event FIFO distributed system simulator implementing the Chandy-Lamport global snapshot algorithm with in-flight channel recording and global conservation invariant verification.

**Core Mechanism**: FIFO directed-channel event engine with marker propagation, per-channel in-flight message capture, causal cut verification, and global token/balance conservation checking.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/KratuSamidha/Chandy-Lamport_Distributed_Sanpshot/blob/master/README.md
- https://github.com/FreddyMartinez/chandy-lamport-go
- https://pkg.go.dev/github.com/saikrishy3808u3qr3pur3q/chandy-lamport-algorithm-in-go

**Gap Analysis**: Classroom Chandy-Lamport repos use multi-process sockets that make deterministic replay and invariant auditing hard; this deterministic discrete-event engine verifies exact conservation of in-flight transfers across arbitrary topologies.

## 3. Key Verification Results & Findings
确定性 FIFO 通道仿真器完整记录节点局部状态与在途消息，自动验证全局守恒不变量。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
