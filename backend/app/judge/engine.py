"""
C-Arena Isolated C Code Judge Engine.

Supports:
1. Docker isolated containers (--network=none, --memory=128m, --cpus=0.5,
   --pids-limit=32, --read-only, --cap-drop=ALL, --security-opt=no-new-privileges, non-root user).
2. Windows OS Sandbox (Low-Integrity Restricted Token + Mandatory Labels + Windows Job Object;
   static compilation with sanitized environment and full NTSTATUS exit-code diagnostics).

Never silently falls back to unsandboxed execution.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import subprocess
import time
from typing import List, Optional
import uuid

from app.core.config import BASE_DIR, settings
from app.judge.windows_sandbox import (
    SandboxInitializationError,
    check_windows_sandbox_available,
    harden_sensitive_path,
    run_in_windows_sandbox,
)


TMP_JUDGE_ROOT = BASE_DIR / "tmp_judge"


class JudgeSandboxError(RuntimeError):
    """Raised when the isolated execution sandbox cannot be initialized or run safely."""


@dataclass
class TestCaseSpec:
    test_case_id: int
    case_number: int
    input_data: str
    expected_output: str
    is_hidden: bool
    marks: int


@dataclass
class CaseEvalResult:
    test_case_id: int
    case_number: int
    is_hidden: bool
    passed: bool
    status: str  # Accepted | Wrong Answer | Runtime Error | Time Limit Exceeded | Compilation Error
    marks_awarded: int
    execution_time_ms: int
    actual_output: Optional[str] = None
    stderr: Optional[str] = None


@dataclass
class JudgeExecutionResult:
    status: str
    score: int
    passed_scored_count: int
    failed_scored_count: int
    tc6_passed: bool
    compile_output: Optional[str]
    execution_time_ms: int
    isolation_backend: str
    cases: List[CaseEvalResult]


def normalize_output(text: str) -> str:
    """Normalize line endings and trailing whitespace for fair output comparison."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    stripped = [line.rstrip() for line in lines]
    while stripped and stripped[-1] == "":
        stripped.pop()
    return "\n".join(stripped)


def _probe_gcc_machine(gcc_exe: str) -> Optional[str]:
    try:
        res = subprocess.run(
            [gcc_exe, "-dumpmachine"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return None


def resolve_gcc_executable() -> tuple[str, str]:
    """
    Locate GCC compiler cleanly, preferring a consistent 64-bit MinGW-w64
    toolchain (x86_64-w64-mingw32) over legacy 32-bit MinGW.org installations.
    """
    explicit = settings.GCC_PATH.strip()
    if explicit:
        p = Path(explicit)
        if p.is_file():
            machine = _probe_gcc_machine(str(p)) or "unknown"
            return str(p), machine
        found = shutil.which(explicit)
        if found:
            machine = _probe_gcc_machine(found) or "unknown"
            return found, machine
        raise JudgeSandboxError(f"Configured C_ARENA_GCC_PATH not found: {explicit}")

    candidates: list[Path] = []
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA", "")
        if local_app:
            winget_pkgs = Path(local_app) / "Microsoft" / "WinGet" / "Packages"
            if winget_pkgs.is_dir():
                for pkg in sorted(winget_pkgs.glob("BrechtSanders.WinLibs*")):
                    candidates.append(pkg / "mingw64" / "bin" / "gcc.exe")
        candidates.extend(
            [
                Path(r"C:\mingw64\bin\gcc.exe"),
                Path(r"C:\msys64\ucrt64\bin\gcc.exe"),
                Path(r"C:\msys64\mingw64\bin\gcc.exe"),
            ]
        )

    which_gcc = shutil.which("gcc")
    if which_gcc:
        candidates.append(Path(which_gcc))

    if os.name == "nt":
        candidates.append(Path(r"C:\MinGW\bin\gcc.exe"))

    seen: set[str] = set()
    available: list[tuple[str, str]] = []
    for cand in candidates:
        resolved = str(cand.resolve()) if cand.exists() else ""
        if not resolved or resolved.lower() in seen:
            continue
        seen.add(resolved.lower())
        machine = _probe_gcc_machine(resolved)
        if machine:
            available.append((resolved, machine))

    if not available:
        raise JudgeSandboxError("No working GCC compiler found.")

    # Prefer 64-bit x86_64 target first to avoid 32-bit WoW64 DLL issues on Windows 11
    for path_str, machine in available:
        if "x86_64" in machine.lower():
            return path_str, machine

    return available[0]


def _is_docker_available() -> bool:
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return False
    try:
        res = subprocess.run(
            [docker_bin, "image", "inspect", settings.DOCKER_IMAGE],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return res.returncode == 0
    except Exception:
        return False


def resolve_judge_backend() -> str:
    mode = settings.JUDGE_MODE.lower().strip()
    if mode == "docker":
        if not _is_docker_available():
            raise JudgeSandboxError(
                f"JUDGE_MODE=docker is configured, but Docker or image '{settings.DOCKER_IMAGE}' is unavailable."
            )
        return "docker"
    if mode == "windows_sandbox":
        ok, detail = check_windows_sandbox_available()
        if not ok:
            raise JudgeSandboxError(f"Windows sandbox unavailable: {detail}")
        resolve_gcc_executable()
        return "windows_sandbox"
    if mode == "auto":
        if _is_docker_available():
            return "docker"
        if os.name == "nt":
            ok, detail = check_windows_sandbox_available()
            if ok:
                resolve_gcc_executable()
                return "windows_sandbox"
            raise JudgeSandboxError(
                f"No isolated execution sandbox available (Docker missing; Windows sandbox check: {detail})."
            )
        raise JudgeSandboxError(
            "No isolated execution sandbox available on this host. Build/enable Docker judge image."
        )
    raise JudgeSandboxError(f"Unsupported JUDGE_MODE '{settings.JUDGE_MODE}'")


def get_judge_health() -> dict:
    try:
        backend = resolve_judge_backend()
        info = {"healthy": True, "backend": backend}
        if backend == "windows_sandbox":
            gcc_path, gcc_machine = resolve_gcc_executable()
            info["gcc_path"] = gcc_path
            info["gcc_machine"] = gcc_machine
        return info
    except JudgeSandboxError as exc:
        return {"healthy": False, "backend": None, "error": str(exc)}


def _sanitize_compile_output(raw: str, workdir: Path) -> str:
    cleaned = raw.replace(str(workdir), "/sandbox").replace(workdir.as_posix(), "/sandbox")
    return cleaned[:8192]


def _evaluate_with_docker(source_code: str, test_cases: List[TestCaseSpec]) -> JudgeExecutionResult:
    TMP_JUDGE_ROOT.mkdir(parents=True, exist_ok=True)
    run_dir = TMP_JUDGE_ROOT / f"run_{uuid.uuid4().hex}"
    run_dir.mkdir(parents=True, exist_ok=True)

    try:
        src_path = run_dir / "main.c"
        src_path.write_text(source_code, encoding="utf-8")

        docker_bin = shutil.which("docker")
        mount_spec = f"{run_dir.resolve()}:/sandbox:rw"
        base_docker_args = [
            docker_bin,
            "run",
            "--rm",
            "--network=none",
            f"--memory={settings.MEMORY_LIMIT_MB}m",
            f"--memory-swap={settings.MEMORY_LIMIT_MB}m",
            "--cpus=0.5",
            "--pids-limit=32",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--user=judge",
            "-v",
            mount_spec,
            "-w",
            "/sandbox",
            settings.DOCKER_IMAGE,
        ]

        try:
            comp = subprocess.run(
                base_docker_args + ["gcc", "-O2", "-std=c11", "-Wall", "main.c", "-o", "main.out", "-lm"],
                capture_output=True,
                text=True,
                timeout=settings.COMPILE_TIMEOUT_SECONDS + 5,
            )
        except subprocess.TimeoutExpired:
            return _compile_error_result("Compilation timed out.", test_cases, "docker")

        compile_log = _sanitize_compile_output((comp.stderr or comp.stdout or "").strip(), run_dir)
        if comp.returncode != 0 or not (run_dir / "main.out").exists():
            return _compile_error_result(compile_log or "Compilation failed.", test_cases, "docker")

        case_results: List[CaseEvalResult] = []
        total_exec_ms = 0

        for tc in sorted(test_cases, key=lambda c: c.case_number):
            ro_args = [
                docker_bin,
                "run",
                "--rm",
                "-i",
                "--network=none",
                f"--memory={settings.MEMORY_LIMIT_MB}m",
                f"--memory-swap={settings.MEMORY_LIMIT_MB}m",
                "--cpus=0.5",
                "--pids-limit=16",
                "--read-only",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges",
                "--user=judge",
                "-v",
                f"{run_dir.resolve()}:/sandbox:ro",
                "-w",
                "/sandbox",
                settings.DOCKER_IMAGE,
                "./main.out",
            ]
            t0 = time.perf_counter()
            timed_out = False
            diagnostic = None
            try:
                proc = subprocess.run(
                    ro_args,
                    input=tc.input_data,
                    capture_output=True,
                    text=True,
                    timeout=settings.EXECUTION_TIMEOUT_SECONDS,
                )
                stdout = proc.stdout[: settings.MAX_OUTPUT_BYTES]
                stderr = proc.stderr[:4096]
                rc = proc.returncode
                if rc != 0:
                    diagnostic = f"Process exited with code {rc}"
            except subprocess.TimeoutExpired:
                timed_out = True
                stdout = ""
                stderr = "Time Limit Exceeded"
                rc = 124

            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            total_exec_ms += elapsed_ms
            case_results.append(
                _grade_case(tc, stdout, stderr, rc, timed_out, elapsed_ms, diagnostic)
            )

        return _aggregate_results(case_results, compile_log, total_exec_ms, "docker")
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)


def _evaluate_with_windows_sandbox(source_code: str, test_cases: List[TestCaseSpec]) -> JudgeExecutionResult:
    TMP_JUDGE_ROOT.mkdir(parents=True, exist_ok=True)
    for sensitive_name in ("c_arena.db", "c_arena.db-wal", "c_arena.db-shm", ".env", "requirements.txt"):
        harden_sensitive_path(BASE_DIR / sensitive_name)

    run_dir = (TMP_JUDGE_ROOT / f"run_{uuid.uuid4().hex}").resolve()
    run_dir.mkdir(parents=True, exist_ok=True)

    gcc_exe, _gcc_machine = resolve_gcc_executable()

    try:
        src_path = run_dir / "main.c"
        out_path = run_dir / "main.exe"
        src_path.write_text(source_code, encoding="utf-8")

        gcc_dir = str(Path(gcc_exe).resolve().parent)
        sysroot = os.environ.get("SYSTEMROOT", r"C:\Windows")
        # Clean stripped env for GCC compilation (zero application secrets or DB vars)
        compile_env = {
            "PATH": f"{gcc_dir};{sysroot}\\System32",
            "SYSTEMROOT": sysroot,
            "WINDIR": sysroot,
            "TEMP": str(run_dir),
            "TMP": str(run_dir),
        }

        try:
            comp = subprocess.run(
                [
                    gcc_exe,
                    "-O2",
                    "-std=c11",
                    "-static",
                    "-static-libgcc",
                    "-Wall",
                    str(src_path),
                    "-o",
                    str(out_path),
                    "-lm",
                ],
                cwd=str(run_dir),
                env=compile_env,
                capture_output=True,
                text=True,
                timeout=settings.COMPILE_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return _compile_error_result(
                "Compilation timed out.",
                test_cases,
                "windows_low_integrity_restricted_jobobject",
            )

        compile_log = _sanitize_compile_output((comp.stderr or comp.stdout or "").strip(), run_dir)
        if comp.returncode != 0 or not out_path.exists():
            return _compile_error_result(
                compile_log or f"Compilation failed (GCC exit code {comp.returncode}).",
                test_cases,
                "windows_low_integrity_restricted_jobobject",
            )

        case_results: List[CaseEvalResult] = []
        total_exec_ms = 0
        runtime_diagnostics: list[str] = []

        for tc in sorted(test_cases, key=lambda c: c.case_number):
            try:
                run_out = run_in_windows_sandbox(
                    executable_path=str(out_path),
                    stdin_data=tc.input_data,
                    workdir=str(run_dir),
                    timeout_sec=settings.EXECUTION_TIMEOUT_SECONDS,
                    memory_limit_mb=settings.MEMORY_LIMIT_MB,
                    max_output_bytes=settings.MAX_OUTPUT_BYTES,
                    runtime_bin_dir=gcc_dir,
                )
            except SandboxInitializationError as exc:
                raise JudgeSandboxError(f"Sandbox execution failed to initialize: {exc}") from exc

            if (run_out.raw_exit_code & 0xFFFFFFFF) in (0xC0000142, 0xC0000135, 0xC0000139, 0xC000026F):
                if run_out.diagnostic and run_out.diagnostic not in runtime_diagnostics:
                    runtime_diagnostics.append(run_out.diagnostic)

            total_exec_ms += run_out.elapsed_ms
            case_results.append(
                _grade_case(
                    tc,
                    run_out.stdout,
                    run_out.stderr,
                    run_out.exit_code,
                    run_out.timed_out,
                    run_out.elapsed_ms,
                    run_out.diagnostic,
                )
            )

        combined_compile_log = compile_log
        if runtime_diagnostics:
            diag_note = "Windows Runtime Initialization Failure: " + "; ".join(runtime_diagnostics)
            combined_compile_log = f"{compile_log}\n{diag_note}".strip() if compile_log else diag_note

        return _aggregate_results(
            case_results,
            combined_compile_log,
            total_exec_ms,
            "windows_low_integrity_restricted_jobobject",
        )
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)


def _compile_error_result(
    compile_output: str,
    test_cases: List[TestCaseSpec],
    backend: str,
) -> JudgeExecutionResult:
    cases = [
        CaseEvalResult(
            test_case_id=tc.test_case_id,
            case_number=tc.case_number,
            is_hidden=tc.is_hidden,
            passed=False,
            status="Compilation Error",
            marks_awarded=0,
            execution_time_ms=0,
            actual_output=None if tc.is_hidden else "",
            stderr=None,
        )
        for tc in sorted(test_cases, key=lambda c: c.case_number)
    ]
    return JudgeExecutionResult(
        status="Compilation Error",
        score=0,
        passed_scored_count=0,
        failed_scored_count=sum(1 for tc in test_cases if tc.is_hidden),
        tc6_passed=False,
        compile_output=compile_output,
        execution_time_ms=0,
        isolation_backend=backend,
        cases=cases,
    )


def _grade_case(
    tc: TestCaseSpec,
    stdout: str,
    stderr: str,
    exit_code: int,
    timed_out: bool,
    elapsed_ms: int,
    diagnostic: Optional[str] = None,
) -> CaseEvalResult:
    if timed_out:
        status = "Time Limit Exceeded"
        passed = False
    elif exit_code != 0:
        status = "Runtime Error"
        passed = False
    else:
        norm_actual = normalize_output(stdout)
        norm_expected = normalize_output(tc.expected_output)
        if norm_actual == norm_expected:
            status = "Accepted"
            passed = True
        else:
            status = "Wrong Answer"
            passed = False

    marks_awarded = 1 if (passed and tc.is_hidden and tc.case_number <= 5) else 0
    if tc.case_number == 6:
        marks_awarded = 0

    visible_err_parts = [p for p in (stderr.strip() if stderr else "", diagnostic or "") if p]
    visible_err = "\n".join(visible_err_parts)[:2048] if visible_err_parts else None

    return CaseEvalResult(
        test_case_id=tc.test_case_id,
        case_number=tc.case_number,
        is_hidden=tc.is_hidden,
        passed=passed,
        status=status,
        marks_awarded=marks_awarded,
        execution_time_ms=elapsed_ms,
        # NEVER retain actual_output or stderr for hidden test cases
        actual_output=None if tc.is_hidden else stdout[:8192],
        stderr=None if tc.is_hidden else visible_err,
    )


def _aggregate_results(
    cases: List[CaseEvalResult],
    compile_output: str,
    total_exec_ms: int,
    backend: str,
) -> JudgeExecutionResult:
    scored_cases = [c for c in cases if c.case_number <= 5]
    tc6 = next((c for c in cases if c.case_number == 6), None)

    score = sum(c.marks_awarded for c in scored_cases)
    passed_scored = sum(1 for c in scored_cases if c.passed)
    failed_scored = len(scored_cases) - passed_scored
    tc6_passed = bool(tc6 and tc6.passed)

    if all(c.passed for c in cases):
        overall_status = "Accepted"
    elif any(c.status == "Time Limit Exceeded" for c in cases):
        overall_status = "Time Limit Exceeded"
    elif any(c.status == "Runtime Error" for c in cases):
        overall_status = "Runtime Error"
    else:
        overall_status = "Wrong Answer"

    return JudgeExecutionResult(
        status=overall_status,
        score=score,
        passed_scored_count=passed_scored,
        failed_scored_count=failed_scored,
        tc6_passed=tc6_passed,
        compile_output=compile_output or None,
        execution_time_ms=total_exec_ms,
        isolation_backend=backend,
        cases=cases,
    )


def evaluate_c_submission(source_code: str, test_cases: List[TestCaseSpec]) -> JudgeExecutionResult:
    if len(source_code.encode("utf-8")) > settings.MAX_SOURCE_BYTES:
        raise ValueError(f"Source code exceeds maximum size of {settings.MAX_SOURCE_BYTES} bytes.")
    if len(test_cases) != 6:
        raise ValueError("Evaluation requires exactly 6 test cases.")

    backend = resolve_judge_backend()
    if backend == "docker":
        return _evaluate_with_docker(source_code, test_cases)
    return _evaluate_with_windows_sandbox(source_code, test_cases)
