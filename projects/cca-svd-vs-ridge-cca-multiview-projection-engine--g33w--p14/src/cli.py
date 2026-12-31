import json
from .cca import RegularizedCCA, make_multiview_dataset


def main():
    X, Y = make_multiview_dataset(160, 40, 35, seed=7)
    X_tr, Y_tr, X_te, Y_te = X[:80], Y[:80], X[80:], Y[80:]
    raw = RegularizedCCA(2, reg_x=1e-8, reg_y=1e-8).fit(X_tr, Y_tr)
    ridge = RegularizedCCA(2, reg_x=0.5, reg_y=0.5).fit(X_tr, Y_tr)
    print(json.dumps({
        "raw_test_corrs": [round(float(v), 4) for v in raw.canonical_correlations(X_te, Y_te)],
        "ridge_test_corrs": [round(float(v), 4) for v in ridge.canonical_correlations(X_te, Y_te)],
        "ridge_wilks_lambda": round(ridge.wilks_lambda(), 6),
    }, indent=2))


if __name__ == "__main__":
    main()
