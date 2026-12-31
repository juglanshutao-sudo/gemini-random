import json
import numpy as np
from .pls_engine import NIPALSPLS, PCRRegressor, make_collinear_dataset


def main():
    X, y = make_collinear_dataset(160, 30, seed=7)
    X_tr, y_tr, X_te, y_te = X[:110], y[:110], X[110:], y[110:]
    out = {}
    for k in (1, 2, 3, 5):
        pls = NIPALSPLS(n_components=k).fit(X_tr, y_tr)
        pcr = PCRRegressor(n_components=k).fit(X_tr, y_tr)
        out[f"k={k}"] = {
            "pls_test_rmse": round(float(np.sqrt(np.mean((pls.predict(X_te).ravel() - y_te) ** 2))), 4),
            "pcr_test_rmse": round(float(np.sqrt(np.mean((pcr.predict(X_te).ravel() - y_te) ** 2))), 4),
        }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
