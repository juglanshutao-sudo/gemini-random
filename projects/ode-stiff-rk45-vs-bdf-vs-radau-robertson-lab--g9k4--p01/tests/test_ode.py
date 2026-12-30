import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from ode_solvers import robertson_rhs, robertson_jac, vdp_rhs, vdp_jac, run_solver


def test_robertson_mass_conservation_and_stiff_speedup():
    y0 = np.array([1.0, 0.0, 0.0])
    radau = run_solver(robertson_rhs, robertson_jac, (0.0, 40.0), y0, "Radau", rtol=1e-6, atol=1e-10, repeats=1)
    rk45 = run_solver(robertson_rhs, robertson_jac, (0.0, 40.0), y0, "RK45", rtol=1e-6, atol=1e-10, repeats=1)
    assert radau["success"] and rk45["success"]
    assert np.max(np.abs(np.sum(radau["y"], axis=0) - 1.0)) < 1e-9
    assert rk45["nfev"] > 50 * radau["nfev"]


def test_vdp_stiff_scaling():
    bdf = run_solver(vdp_rhs(100.0), vdp_jac(100.0), (0.0, 200.0), np.array([2.0, 0.0]), "BDF", repeats=1)
    rk45 = run_solver(vdp_rhs(100.0), vdp_jac(100.0), (0.0, 200.0), np.array([2.0, 0.0]), "RK45", repeats=1)
    assert bdf["success"] and rk45["success"]
    assert rk45["nfev"] > 10 * bdf["nfev"]


def test_invalid_inputs():
    try:
        run_solver(robertson_rhs, robertson_jac, (0.0, 1.0), np.array([1.0, 0.0, 0.0]), "UNKNOWN")
        assert False
    except ValueError:
        pass
    try:
        run_solver(robertson_rhs, robertson_jac, (0.0, 1.0), np.array([np.nan, 0.0, 0.0]), "BDF")
        assert False
    except ValueError:
        pass
