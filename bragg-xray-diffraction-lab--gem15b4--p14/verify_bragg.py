#!/usr/bin/env python3
"""Independent numerical verifier for P14 Bragg X-Ray Crystal Diffraction (Cu FCC reference)."""
from __future__ import annotations

import json
import math


def bragg_two_theta(a: float, lam: float, h: int, k: int, l: int) -> float:
    d = a / math.sqrt(h * h + k * k + l * l)
    return math.degrees(2.0 * math.asin(lam / (2.0 * d)))


def main() -> int:
    # Copper FCC: a = 3.615 Å, Cu K-alpha = 1.5406 Å
    # Standard NIST/ICDD peaks: (111) ≈ 43.30°, (200) ≈ 50.43°, (220) ≈ 74.13°
    a_cu, lam = 3.615, 1.5406
    p111 = bragg_two_theta(a_cu, lam, 1, 1, 1)
    p200 = bragg_two_theta(a_cu, lam, 2, 0, 0)
    p220 = bragg_two_theta(a_cu, lam, 2, 2, 0)
    assert abs(p111 - 43.30) < 0.05, f"Cu(111) mismatch: {p111}"
    assert abs(p200 - 50.43) < 0.05, f"Cu(200) mismatch: {p200}"
    assert abs(p220 - 74.13) < 0.05, f"Cu(220) mismatch: {p220}"
    print(
        json.dumps(
            {
                "status": "PASS",
                "cu_fcc_111_2theta_deg": round(p111, 2),
                "cu_fcc_200_2theta_deg": round(p200, 2),
                "cu_fcc_220_2theta_deg": round(p220, 2),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
