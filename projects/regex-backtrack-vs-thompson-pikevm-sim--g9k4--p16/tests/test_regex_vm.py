import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from regex_vm import compile_pathological_an, run_backtrack, run_thompson, run_pikevm


def test_v2_no_recursion_error_at_n1000():
    prog = compile_pathological_an(1000)
    assert run_thompson(prog, "a")["matched"] is False
    assert run_pikevm(prog, "a")["matched"] is False


def test_v2_exponential_vs_linear_and_guards():
    prog = compile_pathological_an(18)
    s = "a" * 18
    assert run_backtrack(prog, s, max_steps=20000)["aborted_redos"] is True
    assert run_thompson(prog, s)["matched"] is True
    pk = run_pikevm(prog, s)
    assert pk["matched"] is True and pk["captures"] == [0, 18]
    try:
        compile_pathological_an(True)
        assert False
    except ValueError:
        pass
