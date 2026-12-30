"""Sandbox tính toán của Agent: số học thuần chạy được, mọi thứ vươn ra ngoài đều bị từ chối."""

import pytest

from app.rag.python_sandbox import check_code, run_python


def test_a_build_calculation_runs_and_prints_its_result():
    code = (
        "level = 150\n"
        "floors = {'vigor': 10, 'mind': 10, 'endurance': 10, 'strength': 10,\n"
        "          'dexterity': 10, 'intelligence': 10, 'faith': 10, 'arcane': 10}\n"
        "plan = dict(floors, vigor=60, endurance=30, dexterity=40)\n"
        "plan['strength'] = level + 79 - sum(v for k, v in plan.items() if k != 'strength')\n"
        "assert all(10 <= v <= 99 for v in plan.values())\n"
        "print(plan, sum(plan.values()))\n"
    )
    result = run_python(code)
    assert result["status"] == "ok" and result["output"].strip().endswith("229")


@pytest.mark.parametrize(
    "code",
    [
        "import os",
        "from os import system",
        "open('x.txt', 'w')",
        "().__class__.__bases__",
        "'{0.__class__}'.format(1)",
        "eval('1+1')",
        "exec('x=1')",
        "getattr(1, 'real')",
        "class A: pass",
        "with x: pass",
        "__import__('os')",
        "globals()",
        "def _hidden(): pass",
    ],
)
def test_code_that_reaches_outside_plain_calculation_is_refused_before_running(code):
    result = run_python(code)
    assert result["status"] == "error" and "not allowed" in result["error"]


def test_runtime_errors_timeouts_and_floods_are_reported_not_raised():
    assert "ZeroDivisionError" in run_python("print(1 / 0)")["error"]
    assert "AssertionError" in run_python("assert 1 == 2, 'total wrong'")["error"]
    assert "Timed out" in run_python("while True:\n    pass", timeout=1)["error"]
    flood = run_python("while True:\n    print('x' * 100)", timeout=2)
    assert flood["status"] == "error" and len(flood.get("output", "")) <= 4000
    assert run_python("x = 1")["output"].startswith("(no output")


def test_unsafe_builtins_are_absent_even_if_named_indirectly():
    # Tên được kiểm tĩnh; tiến trình con cũng chỉ mở các builtins an toàn.
    with pytest.raises(ValueError):
        check_code("vars()")
    assert "NameError" in run_python("print(hash(1))")["error"]


def test_a_bare_underscore_is_allowed_but_other_underscore_names_are_not():
    ok = run_python("total = 0\nfor _ in range(3):\n    total += 2\nprint(total, (lambda _: _ + 1)(4))")
    assert ok == {"status": "ok", "output": "6 5\n"}
    for code in ["_x = 1", "def f(_x): pass", "print(__loader__)", "__builtins__"]:
        result = run_python(code)
        assert result["status"] == "error" and "not allowed" in result["error"]


def test_math_is_available_without_import_but_stays_locked_down():
    assert run_python("print(math.ceil(2.1), math.comb(5, 2))")["output"] == "3 10\n"
    for code in ["import math", "print(math.__loader__)"]:
        result = run_python(code)
        assert result["status"] == "error" and "not allowed" in result["error"]
