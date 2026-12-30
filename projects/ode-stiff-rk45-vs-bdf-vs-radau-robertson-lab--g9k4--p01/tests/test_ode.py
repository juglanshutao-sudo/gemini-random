import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from ode_solvers import robertson_rhs, robertson_jac, vdp_rhs, vdp_jac, run_solver


def test_jacobians_match_finite_diff():
    eps = 1e-7
    y = np.array([0.8, 2e-5, 0.19998])
    J = robertson_jac(0.0, y)
    for j in range(3):
        dy = np.zeros(3); dy[j] = eps
        fd = (robertson_rhs(0.0, y + dy) - robertson_rhs(0.0, y - dy)) / (2 * eps)
        assert np.allclose(J[:, j], fd, rtol=1e-4, atol=1e-6)
    yv = np.array([1.3, -0.7])
    Jv = vdp_jac(50.0)(0.0, yv)
    for j in range(2):
        dy = np.zeros(2); dy[j] = eps
        fd = (vdp_rhs(50.0)(0.0, yv + dy) - vdp_rhs(50.0)(0.0, yv - dy)) / (2 * eps)
        assert np.allclose(Jv[:, j], fd, rtol=1e-4, atol=1e-6)


def test_robertson_and_vdp_stiff_speedup():
    y0 = np.array([1.0, 0.0, 0.0])
    radau = run_solver(robertson_rhs, robertson_jac, (0.0, 40.0), y0, "Radau", rtol=1e-6, atol=1e-10, repeats=1)
    rk45 = run_solver(robertson_rhs, robertson_jac, (0.0, 40.0), y0, "RK45", rtol=1e-6, atol=1e-10, repeats=1)
    assert radau["success"] and rk45["success"]
    assert np.max(np.abs(np.sum(radau["y"], axis=0) - 1.0)) < 1e-9
    assert rk45["nfev"] > 100 * radau["nfev"]

    bdf = run_solver(vdp_rhs(100.0), vdp_jac(100.0), (0.0, 200.0), np.array([2.0, 0.0]), "BDF", repeats=1)
    rk45_v = run_solver(vdp_rhs(100.0), vdp_jac(100.0), (0.0, 200.0), np.array([2.0, 0.0]), "RK45", repeats=1)
    assert bdf["success"] and rk45_v["success"]
    assert rk45_v["nfev"] > 10 * bdf["nfev"]


def test_invalid_inputs():
    for bad in [
        dict(method="UNKNOWN"),
        dict(y0=np.array([np.nan, 0.0, 0.0])),
        dict(t_span=(5.0, 1.0)),
        dict(rtol=-1e-5),
    ]:
        kw = dict(rhs=robertson_rhs, jac=robertson_jac, t_span=(0.0, 1.0), y0=np.array([1.0, 0.0, 0.0]), method="BDF", repeats=1)
        kw.update(bad)
        try:
            run_solver(**kw)
            assert False
        except ValueError:
            pass
