"""
Windows OS-level isolation runner for untrusted compiled C binaries.

Isolation guarantees enforced at the Windows kernel level:
1. Restricted Token + Low Integrity Level (S-1-16-4096):
   - DISABLE_MAX_PRIVILEGE | SANDBOX_INERT strips all dangerous privileges.
   - Administrators SID disabled.
   - Low Mandatory Integrity Level blocks writes to all Medium/High integrity
     files, registry keys, and processes (No-Write-Up).
   - Kernel Mandatory Label (Medium + NW,NR) applied to the C-Arena database,
     .env secrets, and backend source files so Low-Integrity sandboxed
     processes cannot read OR write application secrets or database files.
2. Windows Job Object:
   - ActiveProcessLimit = 1 (prevents fork bombs / child process creation).
   - ProcessMemoryLimit & JobMemoryLimit = configurable MB (e.g., 128 MB).
   - PerProcessUserTimeLimit = CPU time limit in 100ns ticks.
   - JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE (no orphaned processes).
   - Safe UI restrictions (clipboard/display/system-params/exit-windows),
     avoiding JOB_OBJECT_UILIMIT_DESKTOP/HANDLES/GLOBALATOMS which cause
     0xC0000142 (STATUS_DLL_INIT_FAILED) during Windows CRT/DLL init.
3. Pipe-only detached execution (DETACHED_PROCESS + STARTF_USESTDHANDLES)
   with SetErrorMode suppressing modal crash/DLL dialogs, and a minimal
   sanitized environment block (SYSTEMROOT, WINDIR, SystemDrive, System32/SysWOW64 PATH).
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import os
from pathlib import Path
import threading
import time
from typing import Optional


class SandboxInitializationError(RuntimeError):
    """Raised when OS sandbox primitives cannot be initialized (fail-closed)."""


@dataclass
class SandboxRunOutput:
    stdout: str
    stderr: str
    exit_code: int
    raw_exit_code: int
    timed_out: bool
    elapsed_ms: int
    isolation_mechanism: str
    diagnostic: Optional[str] = None


NTSTATUS_NAMES = {
    0xC0000142: "STATUS_DLL_INIT_FAILED (DLL initialization failed)",
    0xC0000135: "STATUS_DLL_NOT_FOUND (Required runtime DLL not found)",
    0xC0000139: "STATUS_ENTRYPOINT_NOT_FOUND (DLL entry point missing)",
    0xC0000005: "STATUS_ACCESS_VIOLATION (Segmentation fault / invalid memory access)",
    0xC0000094: "STATUS_INTEGER_DIVIDE_BY_ZERO (Division by zero)",
    0xC00000FD: "STATUS_STACK_OVERFLOW (Stack overflow)",
    0xC0000022: "STATUS_ACCESS_DENIED (Permission denied)",
    0xC000001D: "STATUS_ILLEGAL_INSTRUCTION (Illegal CPU instruction)",
    0xC0000409: "STATUS_STACK_BUFFER_OVERRUN (Stack buffer overrun)",
    0xC000026F: "STATUS_ILLEGAL_DLL_RELOCATION (DLL relocation error)",
}


def describe_exit_code(raw_exit_code: int) -> Optional[str]:
    if raw_exit_code == 0:
        return None
    unsigned = raw_exit_code & 0xFFFFFFFF
    if unsigned in NTSTATUS_NAMES:
        return f"Exit code 0x{unsigned:08X}: {NTSTATUS_NAMES[unsigned]}"
    if unsigned >= 0x80000000:
        return f"Abnormal termination with Windows status 0x{unsigned:08X}"
    return f"Process exited with non-zero code {raw_exit_code}"


if os.name == "nt":
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)

    HANDLE = wintypes.HANDLE
    DWORD = wintypes.DWORD
    BOOL = wintypes.BOOL
    LPCWSTR = wintypes.LPCWSTR
    LPWSTR = wintypes.LPWSTR
    LPVOID = wintypes.LPVOID
    SIZE_T = ctypes.c_size_t
    ULONG_PTR = ctypes.c_size_t

    TOKEN_ALL_ACCESS = 0xF01FF
    DISABLE_MAX_PRIVILEGE = 0x00000001
    SANDBOX_INERT = 0x00000002
    TokenIntegrityLevel = 25
    SE_GROUP_INTEGRITY = 0x00000020

    SE_FILE_OBJECT = 1
    LABEL_SECURITY_INFORMATION = 0x00000010

    STARTF_USESTDHANDLES = 0x00000100
    CREATE_SUSPENDED = 0x00000004
    DETACHED_PROCESS = 0x00000008
    CREATE_UNICODE_ENVIRONMENT = 0x00000400
    HANDLE_FLAG_INHERIT = 0x00000001

    SEM_FAILCRITICALERRORS = 0x0001
    SEM_NOGPFAULTERRORBOX = 0x0002
    SEM_NOOPENFILEERRORBOX = 0x8000

    JobObjectBasicUIRestrictions = 4
    JobObjectExtendedLimitInformation = 9

    JOB_OBJECT_LIMIT_PROCESS_TIME = 0x00000002
    JOB_OBJECT_LIMIT_ACTIVE_PROCESS = 0x00000008
    JOB_OBJECT_LIMIT_PROCESS_MEMORY = 0x00000100
    JOB_OBJECT_LIMIT_JOB_MEMORY = 0x00000200
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000

    JOB_OBJECT_UILIMIT_READCLIPBOARD = 0x00000002
    JOB_OBJECT_UILIMIT_WRITECLIPBOARD = 0x00000004
    JOB_OBJECT_UILIMIT_SYSTEMPARAMETERS = 0x00000008
    JOB_OBJECT_UILIMIT_DISPLAYSETTINGS = 0x00000010
    JOB_OBJECT_UILIMIT_EXITWINDOWS = 0x00000080
    SAFE_UI_RESTRICTIONS = (
        JOB_OBJECT_UILIMIT_READCLIPBOARD
        | JOB_OBJECT_UILIMIT_WRITECLIPBOARD
        | JOB_OBJECT_UILIMIT_SYSTEMPARAMETERS
        | JOB_OBJECT_UILIMIT_DISPLAYSETTINGS
        | JOB_OBJECT_UILIMIT_EXITWINDOWS
    )

    WAIT_TIMEOUT = 0x00000102

    class SECURITY_ATTRIBUTES(ctypes.Structure):
        _fields_ = [
            ("nLength", DWORD),
            ("lpSecurityDescriptor", LPVOID),
            ("bInheritHandle", BOOL),
        ]

    class SID_AND_ATTRIBUTES(ctypes.Structure):
        _fields_ = [("Sid", LPVOID), ("Attributes", DWORD)]

    class TOKEN_MANDATORY_LABEL(ctypes.Structure):
        _fields_ = [("Label", SID_AND_ATTRIBUTES)]

    class STARTUPINFOW(ctypes.Structure):
        _fields_ = [
            ("cb", DWORD),
            ("lpReserved", LPWSTR),
            ("lpDesktop", LPWSTR),
            ("lpTitle", LPWSTR),
            ("dwX", DWORD),
            ("dwY", DWORD),
            ("dwXSize", DWORD),
            ("dwYSize", DWORD),
            ("dwXCountChars", DWORD),
            ("dwYCountChars", DWORD),
            ("dwFillAttribute", DWORD),
            ("dwFlags", DWORD),
            ("wShowWindow", wintypes.WORD),
            ("cbReserved2", wintypes.WORD),
            ("lpReserved2", ctypes.POINTER(ctypes.c_byte)),
            ("hStdInput", HANDLE),
            ("hStdOutput", HANDLE),
            ("hStdError", HANDLE),
        ]

    class PROCESS_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("hProcess", HANDLE),
            ("hThread", HANDLE),
            ("dwProcessId", DWORD),
            ("dwThreadId", DWORD),
        ]

    class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", DWORD),
            ("MinimumWorkingSetSize", SIZE_T),
            ("MaximumWorkingSetSize", SIZE_T),
            ("ActiveProcessLimit", DWORD),
            ("Affinity", ULONG_PTR),
            ("PriorityClass", DWORD),
            ("SchedulingClass", DWORD),
        ]

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_uint64),
            ("WriteOperationCount", ctypes.c_uint64),
            ("OtherOperationCount", ctypes.c_uint64),
            ("ReadTransferCount", ctypes.c_uint64),
            ("WriteTransferCount", ctypes.c_uint64),
            ("OtherTransferCount", ctypes.c_uint64),
        ]

    class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", IO_COUNTERS),
            ("ProcessMemoryLimit", SIZE_T),
            ("JobMemoryLimit", SIZE_T),
            ("PeakProcessMemoryUsed", SIZE_T),
            ("PeakJobMemoryUsed", SIZE_T),
        ]

    class JOBOBJECT_BASIC_UI_RESTRICTIONS(ctypes.Structure):
        _fields_ = [("UIRestrictionsClass", DWORD)]

    kernel32.GetCurrentProcess.argtypes = []
    kernel32.GetCurrentProcess.restype = HANDLE

    kernel32.SetErrorMode.argtypes = [ctypes.c_uint]
    kernel32.SetErrorMode.restype = ctypes.c_uint

    advapi32.OpenProcessToken.argtypes = [HANDLE, DWORD, ctypes.POINTER(HANDLE)]
    advapi32.OpenProcessToken.restype = BOOL

    advapi32.CreateRestrictedToken.argtypes = [
        HANDLE, DWORD, DWORD, LPVOID, DWORD, LPVOID, DWORD, LPVOID, ctypes.POINTER(HANDLE)
    ]
    advapi32.CreateRestrictedToken.restype = BOOL

    advapi32.ConvertStringSidToSidW.argtypes = [LPCWSTR, ctypes.POINTER(LPVOID)]
    advapi32.ConvertStringSidToSidW.restype = BOOL

    advapi32.SetTokenInformation.argtypes = [HANDLE, ctypes.c_int, LPVOID, DWORD]
    advapi32.SetTokenInformation.restype = BOOL

    advapi32.GetLengthSid.argtypes = [LPVOID]
    advapi32.GetLengthSid.restype = DWORD

    advapi32.CreateProcessAsUserW.argtypes = [
        HANDLE, LPCWSTR, LPWSTR, LPVOID, LPVOID, BOOL, DWORD, LPVOID, LPCWSTR, LPVOID, ctypes.POINTER(PROCESS_INFORMATION)
    ]
    advapi32.CreateProcessAsUserW.restype = BOOL

    advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        LPCWSTR, DWORD, ctypes.POINTER(LPVOID), LPVOID
    ]
    advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = BOOL

    advapi32.GetSecurityDescriptorSacl.argtypes = [
        LPVOID, ctypes.POINTER(BOOL), ctypes.POINTER(LPVOID), ctypes.POINTER(BOOL)
    ]
    advapi32.GetSecurityDescriptorSacl.restype = BOOL

    advapi32.SetNamedSecurityInfoW.argtypes = [
        LPCWSTR, ctypes.c_int, DWORD, LPVOID, LPVOID, LPVOID, LPVOID
    ]
    advapi32.SetNamedSecurityInfoW.restype = DWORD

    kernel32.LocalFree.argtypes = [LPVOID]
    kernel32.LocalFree.restype = LPVOID

    kernel32.CreatePipe.argtypes = [
        ctypes.POINTER(HANDLE), ctypes.POINTER(HANDLE), ctypes.POINTER(SECURITY_ATTRIBUTES), DWORD
    ]
    kernel32.CreatePipe.restype = BOOL

    kernel32.SetHandleInformation.argtypes = [HANDLE, DWORD, DWORD]
    kernel32.SetHandleInformation.restype = BOOL

    kernel32.CreateJobObjectW.argtypes = [LPVOID, LPCWSTR]
    kernel32.CreateJobObjectW.restype = HANDLE

    kernel32.SetInformationJobObject.argtypes = [HANDLE, ctypes.c_int, LPVOID, DWORD]
    kernel32.SetInformationJobObject.restype = BOOL

    kernel32.AssignProcessToJobObject.argtypes = [HANDLE, HANDLE]
    kernel32.AssignProcessToJobObject.restype = BOOL

    kernel32.TerminateJobObject.argtypes = [HANDLE, ctypes.c_uint]
    kernel32.TerminateJobObject.restype = BOOL

    kernel32.ResumeThread.argtypes = [HANDLE]
    kernel32.ResumeThread.restype = DWORD

    kernel32.WaitForSingleObject.argtypes = [HANDLE, DWORD]
    kernel32.WaitForSingleObject.restype = DWORD

    kernel32.GetExitCodeProcess.argtypes = [HANDLE, ctypes.POINTER(DWORD)]
    kernel32.GetExitCodeProcess.restype = BOOL

    kernel32.ReadFile.argtypes = [HANDLE, LPVOID, DWORD, ctypes.POINTER(DWORD), LPVOID]
    kernel32.ReadFile.restype = BOOL

    kernel32.WriteFile.argtypes = [HANDLE, LPVOID, DWORD, ctypes.POINTER(DWORD), LPVOID]
    kernel32.WriteFile.restype = BOOL

    kernel32.CloseHandle.argtypes = [HANDLE]
    kernel32.CloseHandle.restype = BOOL


def harden_sensitive_path(path: Path) -> None:
    """
    Apply Medium Mandatory Level with No-Read-Up and No-Write-Up (NW, NR)
    so Low-Integrity sandboxed processes cannot read or write sensitive files
    such as the SQLite database, WAL files, .env, or backend source files.
    """
    if os.name != "nt" or not path.exists():
        return
    sd = LPVOID()
    if not advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW(
        "S:(ML;;NRNW;;;ME)", 1, ctypes.byref(sd), None
    ):
        return
    try:
        present = BOOL(False)
        defaulted = BOOL(False)
        sacl = LPVOID()
        if advapi32.GetSecurityDescriptorSacl(
            sd, ctypes.byref(present), ctypes.byref(sacl), ctypes.byref(defaulted)
        ):
            advapi32.SetNamedSecurityInfoW(
                str(path),
                SE_FILE_OBJECT,
                LABEL_SECURITY_INFORMATION,
                None,
                None,
                None,
                sacl,
            )
    finally:
        kernel32.LocalFree(sd)


def _create_low_integrity_restricted_token() -> HANDLE:
    h_tok = HANDLE()
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), TOKEN_ALL_ACCESS, ctypes.byref(h_tok)):
        raise SandboxInitializationError(f"OpenProcessToken failed: {ctypes.get_last_error()}")

    s_admin = LPVOID()
    s_low = LPVOID()
    try:
        if not advapi32.ConvertStringSidToSidW("S-1-5-32-544", ctypes.byref(s_admin)):
            raise SandboxInitializationError("Failed to convert Administrators SID")
        if not advapi32.ConvertStringSidToSidW("S-1-16-4096", ctypes.byref(s_low)):
            raise SandboxInitializationError("Failed to convert Low Integrity SID")

        disable_sids = (SID_AND_ATTRIBUTES * 1)()
        disable_sids[0].Sid = s_admin
        disable_sids[0].Attributes = 0

        h_res_tok = HANDLE()
        if not advapi32.CreateRestrictedToken(
            h_tok,
            DISABLE_MAX_PRIVILEGE | SANDBOX_INERT,
            1,
            ctypes.byref(disable_sids),
            0,
            None,
            0,
            None,
            ctypes.byref(h_res_tok),
        ):
            raise SandboxInitializationError(f"CreateRestrictedToken failed: {ctypes.get_last_error()}")

        tml = TOKEN_MANDATORY_LABEL()
        tml.Label.Sid = s_low
        tml.Label.Attributes = SE_GROUP_INTEGRITY
        if not advapi32.SetTokenInformation(
            h_res_tok,
            TokenIntegrityLevel,
            ctypes.byref(tml),
            ctypes.sizeof(tml) + advapi32.GetLengthSid(s_low),
        ):
            kernel32.CloseHandle(h_res_tok)
            raise SandboxInitializationError(f"SetTokenInformation(Low) failed: {ctypes.get_last_error()}")

        return h_res_tok
    finally:
        kernel32.CloseHandle(h_tok)
        if s_admin:
            kernel32.LocalFree(s_admin)
        if s_low:
            kernel32.LocalFree(s_low)


def _create_job_object(timeout_sec: float, memory_limit_mb: int) -> HANDLE:
    h_job = kernel32.CreateJobObjectW(None, None)
    if not h_job:
        raise SandboxInitializationError(f"CreateJobObjectW failed: {ctypes.get_last_error()}")

    ext_info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    mem_bytes = memory_limit_mb * 1024 * 1024
    cpu_100ns = int(max(timeout_sec, 0.5) * 10_000_000)

    ext_info.BasicLimitInformation.LimitFlags = (
        JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        | JOB_OBJECT_LIMIT_ACTIVE_PROCESS
        | JOB_OBJECT_LIMIT_PROCESS_MEMORY
        | JOB_OBJECT_LIMIT_JOB_MEMORY
        | JOB_OBJECT_LIMIT_PROCESS_TIME
    )
    ext_info.BasicLimitInformation.ActiveProcessLimit = 1
    ext_info.BasicLimitInformation.PerProcessUserTimeLimit = cpu_100ns
    ext_info.ProcessMemoryLimit = mem_bytes
    ext_info.JobMemoryLimit = mem_bytes

    if not kernel32.SetInformationJobObject(
        h_job,
        JobObjectExtendedLimitInformation,
        ctypes.byref(ext_info),
        ctypes.sizeof(ext_info),
    ):
        err = ctypes.get_last_error()
        kernel32.CloseHandle(h_job)
        raise SandboxInitializationError(f"SetInformationJobObject(Extended) failed: {err}")

    ui_info = JOBOBJECT_BASIC_UI_RESTRICTIONS()
    ui_info.UIRestrictionsClass = SAFE_UI_RESTRICTIONS
    kernel32.SetInformationJobObject(
        h_job,
        JobObjectBasicUIRestrictions,
        ctypes.byref(ui_info),
        ctypes.sizeof(ui_info),
    )
    return h_job


def _build_sanitized_env_block(runtime_bin_dir: Optional[str] = None) -> ctypes.Array:
    sysroot = os.environ.get("SYSTEMROOT", r"C:\Windows")
    sysdrive = os.environ.get("SystemDrive", "C:")
    path_entries = [
        str(Path(sysroot) / "System32"),
        str(Path(sysroot) / "SysWOW64"),
    ]
    if runtime_bin_dir:
        path_entries.append(runtime_bin_dir)

    env_pairs = [
        f"SYSTEMROOT={sysroot}",
        f"WINDIR={sysroot}",
        f"SystemDrive={sysdrive}",
        f"PATH={';'.join(path_entries)}",
    ]
    return ctypes.create_unicode_buffer("\0".join(env_pairs) + "\0\0")


def _read_pipe_to_limit(pipe_handle: HANDLE, max_bytes: int, out_chunks: list[bytes]) -> None:
    total = 0
    buf = ctypes.create_string_buffer(4096)
    bytes_read = DWORD(0)
    while True:
        ok = kernel32.ReadFile(pipe_handle, buf, 4096, ctypes.byref(bytes_read), None)
        if not ok or bytes_read.value == 0:
            break
        n = bytes_read.value
        if total < max_bytes:
            take = min(n, max_bytes - total)
            out_chunks.append(buf.raw[:take])
            total += take


def _write_pipe_and_close(pipe_handle: HANDLE, data: bytes) -> None:
    try:
        view = memoryview(data)
        offset = 0
        written = DWORD(0)
        while offset < len(view):
            chunk = bytes(view[offset : offset + 4096])
            ok = kernel32.WriteFile(pipe_handle, chunk, len(chunk), ctypes.byref(written), None)
            if not ok or written.value == 0:
                break
            offset += written.value
    finally:
        kernel32.CloseHandle(pipe_handle)


def check_windows_sandbox_available() -> tuple[bool, str]:
    if os.name != "nt":
        return False, "Not running on Windows"
    try:
        tok = _create_low_integrity_restricted_token()
        kernel32.CloseHandle(tok)
        return True, "Windows Restricted Token (Low Integrity S-1-16-4096) + Job Object"
    except Exception as exc:
        return False, str(exc)


def run_in_windows_sandbox(
    executable_path: str,
    stdin_data: str,
    workdir: str,
    timeout_sec: float = 2.0,
    memory_limit_mb: int = 128,
    max_output_bytes: int = 65536,
    runtime_bin_dir: Optional[str] = None,
) -> SandboxRunOutput:
    """
    Execute a compiled C executable inside a Windows Low-Integrity
    Restricted Token bound to a strict Windows Job Object using detached pipe I/O.
    """
    if os.name != "nt":
        raise SandboxInitializationError("Windows sandbox requested on non-Windows OS")

    abs_exe = str(Path(executable_path).resolve())
    abs_workdir = str(Path(workdir).resolve())
    if not Path(abs_exe).is_file():
        raise SandboxInitializationError(f"Compiled binary missing at {abs_exe}")

    h_res_tok = None
    h_job = None
    h_in_r = h_in_w = h_out_r = h_out_w = h_err_r = h_err_w = None
    pi = PROCESS_INFORMATION()
    prev_error_mode = kernel32.SetErrorMode(
        SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX
    )

    try:
        h_res_tok = _create_low_integrity_restricted_token()
        h_job = _create_job_object(timeout_sec, memory_limit_mb)

        sa = SECURITY_ATTRIBUTES()
        sa.nLength = ctypes.sizeof(SECURITY_ATTRIBUTES)
        sa.lpSecurityDescriptor = None
        sa.bInheritHandle = True

        h_in_r, h_in_w = HANDLE(), HANDLE()
        h_out_r, h_out_w = HANDLE(), HANDLE()
        h_err_r, h_err_w = HANDLE(), HANDLE()

        if not kernel32.CreatePipe(ctypes.byref(h_in_r), ctypes.byref(h_in_w), ctypes.byref(sa), 0):
            raise SandboxInitializationError("CreatePipe(stdin) failed")
        if not kernel32.CreatePipe(ctypes.byref(h_out_r), ctypes.byref(h_out_w), ctypes.byref(sa), 0):
            raise SandboxInitializationError("CreatePipe(stdout) failed")
        if not kernel32.CreatePipe(ctypes.byref(h_err_r), ctypes.byref(h_err_w), ctypes.byref(sa), 0):
            raise SandboxInitializationError("CreatePipe(stderr) failed")

        kernel32.SetHandleInformation(h_in_w, HANDLE_FLAG_INHERIT, 0)
        kernel32.SetHandleInformation(h_out_r, HANDLE_FLAG_INHERIT, 0)
        kernel32.SetHandleInformation(h_err_r, HANDLE_FLAG_INHERIT, 0)

        si = STARTUPINFOW()
        si.cb = ctypes.sizeof(STARTUPINFOW)
        si.dwFlags = STARTF_USESTDHANDLES
        si.hStdInput = h_in_r
        si.hStdOutput = h_out_w
        si.hStdError = h_err_w

        env_buf = _build_sanitized_env_block(runtime_bin_dir)
        cmd_buf = ctypes.create_unicode_buffer(f'"{abs_exe}"')

        creation_flags = CREATE_SUSPENDED | DETACHED_PROCESS | CREATE_UNICODE_ENVIRONMENT

        ok = advapi32.CreateProcessAsUserW(
            h_res_tok,
            abs_exe,
            cmd_buf,
            None,
            None,
            True,
            creation_flags,
            env_buf,
            abs_workdir,
            ctypes.byref(si),
            ctypes.byref(pi),
        )
        if not ok:
            err = ctypes.get_last_error()
            raise SandboxInitializationError(f"CreateProcessAsUserW failed with Win32 error {err}")

        for h in (h_in_r, h_out_w, h_err_w):
            kernel32.CloseHandle(h)
        h_in_r = h_out_w = h_err_w = None

        if not kernel32.AssignProcessToJobObject(h_job, pi.hProcess):
            err = ctypes.get_last_error()
            kernel32.TerminateJobObject(h_job, 1)
            raise SandboxInitializationError(f"AssignProcessToJobObject failed: {err}")

        stdout_chunks: list[bytes] = []
        stderr_chunks: list[bytes] = []

        t_in = threading.Thread(
            target=_write_pipe_and_close,
            args=(h_in_w, stdin_data.encode("utf-8")),
            daemon=True,
        )
        t_out = threading.Thread(
            target=_read_pipe_to_limit,
            args=(h_out_r, max_output_bytes, stdout_chunks),
            daemon=True,
        )
        t_err = threading.Thread(
            target=_read_pipe_to_limit,
            args=(h_err_r, max_output_bytes, stderr_chunks),
            daemon=True,
        )

        start_time = time.perf_counter()
        t_out.start()
        t_err.start()
        t_in.start()
        h_in_w = None

        kernel32.ResumeThread(pi.hThread)

        wait_ms = int(max(timeout_sec, 0.2) * 1000)
        wait_res = kernel32.WaitForSingleObject(pi.hProcess, wait_ms)
        timed_out = wait_res == WAIT_TIMEOUT

        if timed_out:
            kernel32.TerminateJobObject(h_job, 124)
            kernel32.WaitForSingleObject(pi.hProcess, 1000)

        elapsed_ms = int((time.perf_counter() - start_time) * 1000)

        exit_code_dw = DWORD(0)
        kernel32.GetExitCodeProcess(pi.hProcess, ctypes.byref(exit_code_dw))
        raw_exit = exit_code_dw.value
        exit_code = raw_exit if raw_exit < 0x80000000 else raw_exit - 0x100000000

        t_in.join(timeout=1.0)
        t_out.join(timeout=1.0)
        t_err.join(timeout=1.0)

        stdout_str = b"".join(stdout_chunks).decode("utf-8", errors="replace")
        stderr_str = b"".join(stderr_chunks).decode("utf-8", errors="replace")
        diag = None if timed_out else describe_exit_code(raw_exit)

        return SandboxRunOutput(
            stdout=stdout_str,
            stderr=stderr_str,
            exit_code=exit_code,
            raw_exit_code=raw_exit,
            timed_out=timed_out,
            elapsed_ms=elapsed_ms,
            isolation_mechanism="windows_low_integrity_restricted_jobobject",
            diagnostic=diag,
        )
    finally:
        kernel32.SetErrorMode(prev_error_mode)
        for h in (h_in_r, h_in_w, h_out_r, h_out_w, h_err_r, h_err_w, pi.hThread, pi.hProcess, h_job, h_res_tok):
            if h:
                kernel32.CloseHandle(h)
