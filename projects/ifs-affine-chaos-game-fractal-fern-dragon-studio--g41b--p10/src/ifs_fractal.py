import numpy as np

PRESETS = {
    "barnsley_fern": [
        (0.01, 0.00, 0.00, 0.00, 0.16, 0.0, 0.0),
        (0.85, 0.85, 0.04, -0.04, 0.85, 0.0, 1.6),
        (0.07, 0.20, -0.26, 0.23, 0.22, 0.0, 1.6),
        (0.07, -0.15, 0.28, 0.26, 0.24, 0.0, 0.44),
    ],
    "sierpinski": [
        (1 / 3, 0.5, 0.0, 0.0, 0.5, 0.0, 0.0),
        (1 / 3, 0.5, 0.0, 0.0, 0.5, 0.5, 0.0),
        (1 / 3, 0.5, 0.0, 0.0, 0.5, 0.25, 0.4330127),
    ],
    "heighway_dragon": [
        (0.5, 0.5, -0.5, 0.5, 0.5, 0.0, 0.0),
        (0.5, -0.5, -0.5, 0.5, -0.5, 1.0, 0.0),
    ],
}


def validate_rules(rules: list[tuple[float, float, float, float, float, float, float]]) -> None:
    if not rules:
        raise ValueError("IFS rules must be non-empty")
    total_p = 0.0
    for r in rules:
        p, a, b, c, d, _, _ = r
        if p < 0.0:
            raise ValueError("Rule probabilities must be non-negative")
        total_p += p
        M = np.array([[a, b], [c, d]], dtype=np.float64)
        spec = float(np.max(np.abs(np.linalg.eigvals(M))))
        if spec >= 1.0:
            raise ValueError(f"Affine map is not a contraction (spectral radius={spec:.4f})")
    if total_p <= 0.0:
        raise ValueError("Total probability must be positive")


def chaos_game(preset: str = "barnsley_fern", n_points: int = 10000, burn_in: int = 50, seed: int = 42, rules=None) -> np.ndarray:
    if rules is None:
        if preset not in PRESETS:
            raise ValueError(f"Unknown preset: {preset}")
        rules = PRESETS[preset]
    validate_rules(rules)
    if isinstance(n_points, bool) or not isinstance(n_points, int) or n_points < 1:
        raise ValueError("n_points must be an integer >= 1")
    if isinstance(burn_in, bool) or not isinstance(burn_in, int) or burn_in < 0:
        raise ValueError("burn_in must be a non-negative integer")

    probs = np.array([r[0] for r in rules], dtype=np.float64)
    probs = probs / np.sum(probs)
    cdf = np.cumsum(probs)
    cdf[-1] = 1.0

    rng = np.random.default_rng(seed)
    us = rng.random(n_points + burn_in)
    idxs = np.minimum(np.searchsorted(cdf, us), len(rules) - 1)
    pts = np.empty((n_points, 2), dtype=np.float64)
    x, y = 0.0, 0.0
    for k, idx in enumerate(idxs):
        _, a, b, c, d, e, f = rules[int(idx)]
        x, y = a * x + b * y + e, c * x + d * y + f
        if k >= burn_in:
            pts[k - burn_in, 0] = x
            pts[k - burn_in, 1] = y
    return pts
