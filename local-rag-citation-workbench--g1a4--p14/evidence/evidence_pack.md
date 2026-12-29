# Evidence Verification Pack (Local SQLite FTS5 + TF-IDF)

## Claim 1: [GROUNDED]
- **Statement**: The battery module has a nominal capacity of 4200 mAh.
- **Citation**: `battery_spec.md` › `Thermal Limits` (chars `47–152`)

## Claim 2: [CONTRADICTION]
- **Statement**: Lab cycling demonstrated 5000 full cycles at 1C discharge.
- **Citation**: `battery_spec.md` › `Cycle Life` (chars `167–280`)
- **Audit Note**: Numeric mismatch: claim has ['5000'] vs passage ['1800', '80']

## Claim 3: [UNSUPPORTED]
- **Statement**: The module uses a nuclear isotope thruster.
- **Audit Note**: Low lexical/semantic overlap with top passage
