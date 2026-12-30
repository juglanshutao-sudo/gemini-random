import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from regex_vm import compile_pathological_an, run_backtrack, run_thompson, run_pikevm


def test_exponential_vs_linear_scaling():
    prog = compile_pathological_an(18)
    s = "a" * 18
    bt = run_backtrack(prog, s, max_steps=20000)
    th = run_thompson(prog, s)
    pk = run_pikevm(prog, s)
    assert bt["aborted_redos"] is True
    assert th["matched"] is True and th["steps"] < 3000
    assert pk["matched"] is True and pk["captures"] == [0, 18]


def test_non_match():
    prog = compile_pathological_an(5)
    assert run_thompson(prog, "aaaa")["matched"] is False
    assert run_pikevm(prog, "aaaa")["matched"] is False
