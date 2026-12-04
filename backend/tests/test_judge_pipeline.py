from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.judge.engine import TestCaseSpec, evaluate_c_submission, get_judge_health, resolve_gcc_executable


def _make_cases(pairs: list[tuple[str, str]]) -> list[TestCaseSpec]:
    assert len(pairs) == 6
    return [
        TestCaseSpec(
            test_case_id=i,
            case_number=i,
            input_data=inp,
            expected_output=out,
            is_hidden=(i <= 5),
            marks=(1 if i <= 5 else 0),
        )
        for i, (inp, out) in enumerate(pairs, start=1)
    ]


def test_gcc_health_and_architecture():
    gcc_exe, machine = resolve_gcc_executable()
    assert Path(gcc_exe).is_file()
    assert machine
    health = get_judge_health()
    assert health["healthy"] is True
    assert health["gcc_path"] == gcc_exe
    assert health["gcc_machine"] == machine


def test_hello_world():
    tcs = _make_cases([("", "Hello, C-Arena!\n")] * 6)
    code = '#include <stdio.h>\nint main(void) { printf("Hello, C-Arena!\\n"); return 0; }\n'
    res = evaluate_c_submission(code, tcs)
    assert res.status == "Accepted"
    assert res.score == 5
    assert res.tc6_passed is True
    assert res.cases[5].actual_output.strip() == "Hello, C-Arena!"


def test_scanf_and_printf_multiple_inputs():
    tcs = _make_cases(
        [
            ("3 7\n", "10 21\n"),
            ("-5 4\n", "-1 -20\n"),
            ("0 99\n", "99 0\n"),
            ("100 200\n", "300 20000\n"),
            ("-8 -9\n", "-17 72\n"),
            ("12 5\n", "17 60\n"),
        ]
    )
    code = (
        "#include <stdio.h>\n"
        "int main(void) {\n"
        "    int a, b;\n"
        '    if (scanf("%d %d", &a, &b) != 2) return 1;\n'
        '    printf("%d %d\\n", a + b, a * b);\n'
        "    return 0;\n"
        "}\n"
    )
    res = evaluate_c_submission(code, tcs)
    assert res.status == "Accepted"
    assert res.score == 5
    assert res.tc6_passed is True


def test_loops():
    tcs = _make_cases(
        [
            ("1\n", "1\n"),
            ("5\n", "15\n"),
            ("10\n", "55\n"),
            ("100\n", "5050\n"),
            ("0\n", "0\n"),
            ("4\n", "10\n"),
        ]
    )
    code = (
        "#include <stdio.h>\n"
        "int main(void) {\n"
        "    int n, sum = 0;\n"
        '    scanf("%d", &n);\n'
        "    for (int i = 1; i <= n; i++) sum += i;\n"
        '    printf("%d\\n", sum);\n'
        "    return 0;\n"
        "}\n"
    )
    res = evaluate_c_submission(code, tcs)
    assert res.status == "Accepted"
    assert res.score == 5
    assert res.tc6_passed is True


def test_arrays():
    tcs = _make_cases(
        [
            ("3\n1 2 3\n", "3 2 1\n"),
            ("1\n42\n", "42\n"),
            ("5\n10 20 30 40 50\n", "50 40 30 20 10\n"),
            ("4\n-1 0 1 2\n", "2 1 0 -1\n"),
            ("2\n9 8\n", "8 9\n"),
            ("4\n5 6 7 8\n", "8 7 6 5\n"),
        ]
    )
    code = (
        "#include <stdio.h>\n"
        "int main(void) {\n"
        "    int n, a[100];\n"
        '    scanf("%d", &n);\n'
        '    for (int i = 0; i < n; i++) scanf("%d", &a[i]);\n'
        '    for (int i = n - 1; i >= 0; i--) printf("%d%s", a[i], i ? " " : "\\n");\n'
        "    return 0;\n"
        "}\n"
    )
    res = evaluate_c_submission(code, tcs)
    assert res.status == "Accepted"
    assert res.score == 5
    assert res.tc6_passed is True


def test_compilation_error():
    tcs = _make_cases([("", "ok\n")] * 6)
    code = "#include <stdio.h>\nint main(void) { undeclared_var = 5; return 0; }\n"
    res = evaluate_c_submission(code, tcs)
    assert res.status == "Compilation Error"
    assert res.score == 0
    assert res.compile_output


def test_runtime_errors_capture_diagnostics():
    tcs = _make_cases([("", "ok\n")] * 6)

    # Non-zero exit code
    code_nonzero = "#include <stdio.h>\nint main(void) { fprintf(stderr, \"bad input\\n\"); return 42; }\n"
    res_nz = evaluate_c_submission(code_nonzero, tcs)
    assert res_nz.status == "Runtime Error"
    assert res_nz.score == 0
    assert "42" in (res_nz.cases[5].stderr or "")
    assert "bad input" in (res_nz.cases[5].stderr or "")

    # Crash (null pointer dereference -> 0xC0000005)
    code_segfault = "#include <stdio.h>\nint main(void) { volatile int *p = NULL; *p = 1; return 0; }\n"
    res_sf = evaluate_c_submission(code_segfault, tcs)
    assert res_sf.status == "Runtime Error"
    assert res_sf.score == 0
    assert res_sf.cases[5].stderr is not None
    assert "0xC0000005" in res_sf.cases[5].stderr
