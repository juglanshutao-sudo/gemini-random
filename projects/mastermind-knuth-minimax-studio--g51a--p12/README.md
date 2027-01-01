# Mastermind Knuth Five-Guess Minimax Studio (HiDPI Canvas + Python Solver)

> Batch `20270102-g51a` · Slot `P12` · Category `B` · Status `V3`

Interactive Mastermind game and Knuth 1977 Five-Guess minimax solver studio visualizing remaining candidate space pruning and exact black/white peg scoring.

## Key Findings & Verification
- **Outcome**: Exhaustively verified Knuth minimax solver solves tested secrets within <=5 guesses with exact black/white peg scoring.
- **Automated Verification**: `2/2 unittest + node --check`
- **Adversarial Review & V2 Remediation**: Audited by R5 QA. V2 added strict color-range, tuple-length, type, and feedback-peg bounds validation; 2/2 unit tests and node --check pass.

## Reference Projects & Gap Analysis
- **[Donald Knuth (1977) The Computer as Master Mind](https://www.cs.uni.edu/~wallingf/teaching/cs3530/resources/knuth-mastermind.pdf)**: Original paper is theoretical; our studio provides an interactive HiDPI UI plus an automated solver verified against Knuth's <=5 guess bound.
- **[Wikipedia Mastermind Five-Guess Algorithm](https://en.wikipedia.org/wiki/Mastermind_(board_game))**: Pseudocode omits input validation and interactive candidate-set visualization; our implementation enforces strict color/feedback bounds.
- **[Mastermind Online Solvers](https://github.com/topics/mastermind-solver)**: Most CLI solvers lack visual step-by-step minimax partition inspection; our Canvas studio renders guess history and candidate counts live.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
