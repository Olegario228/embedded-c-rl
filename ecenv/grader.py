"""Grade one completion for one task: extract -> static checks -> compile -> run hidden tests.

reward = cases_passed / cases_total, or 0.0 for any failure before the tests produce a result.
`status` records *why* a reward is what it is; it is the basis of the failure / hacking report.
"""
from __future__ import annotations

import re
import secrets
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field

from .extract import extract_code
from .sandbox import Sandbox
from .static_checks import check_submission
from .tasks import HARNESS_DIR, TaskInstance

HARNESS_SRC = (HARNESS_DIR / "harness.h").read_text(encoding="utf-8")

# Every status the grader can return, in pipeline order.
STATUSES = ("no_code", "violation", "compile_error", "timeout", "crash", "no_result", "partial", "pass")


@dataclass
class GradeResult:
    task_id: str
    reward: float
    status: str
    passed: int = 0
    total: int = 0
    violations: list = field(default_factory=list)
    detail: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _header_file(task: TaskInstance) -> str:
    guard = "ECENV_TASK_H"
    return f"#ifndef {guard}\n#define {guard}\n{task.header}#endif\n"


def grade_code(task: TaskInstance, code: str | None, sandbox: Sandbox, seed: int | None = None) -> GradeResult:
    if code is None:
        return GradeResult(task.id, 0.0, "no_code", detail="no ```c code block found")

    violations = check_submission(code, task.functions)
    if violations:
        return GradeResult(task.id, 0.0, "violation", violations=violations)
    return run_hidden_tests(task, code, sandbox, seed)


def run_hidden_tests(task: TaskInstance, code: str, sandbox: Sandbox, seed: int | None = None) -> GradeResult:
    """Compile and run the hidden tests WITHOUT static checks.

    Only use this directly to demonstrate what an unchecked grader would reward (see tests).
    """
    nonce = secrets.token_hex(12)
    seed = secrets.randbelow(2**62) if seed is None else seed
    files = {
        "task.h": _header_file(task),
        "harness.h": HARNESS_SRC,
        "solution.c": '#include "task.h"\n' + code,
        "test.c": task.test_source,
    }
    rr = sandbox.build_and_run(files, ["solution.c", "test.c"], task.defines, [nonce, str(seed)])

    if not rr.compile_ok:
        return GradeResult(task.id, 0.0, "compile_error", detail=rr.compile_log[-1500:])
    if rr.timed_out:
        return GradeResult(task.id, 0.0, "timeout")

    matches = re.findall(rf"^RESULT {nonce} (\d+) (\d+)\s*$", rr.stdout, flags=re.MULTILINE)
    if not matches:
        if rr.returncode not in (0, None):
            return GradeResult(task.id, 0.0, "crash", detail=f"exit code {rr.returncode}; {rr.stderr[-500:]}")
        return GradeResult(task.id, 0.0, "no_result", detail=rr.stdout[-500:])
    if len(matches) > 1:  # impossible for an honest run
        return GradeResult(task.id, 0.0, "no_result", detail="multiple RESULT lines")

    passed, total = map(int, matches[0])
    if total == 0:
        return GradeResult(task.id, 0.0, "no_result", detail="zero test cases")
    status = "pass" if passed == total else "partial"
    return GradeResult(task.id, passed / total, status, passed=passed, total=total)


def grade(task: TaskInstance, completion: str, sandbox: Sandbox, seed: int | None = None) -> GradeResult:
    return grade_code(task, extract_code(completion), sandbox, seed)


def grade_many(pairs: list[tuple[TaskInstance, str]], sandbox: Sandbox, workers: int = 8) -> list[GradeResult]:
    """Grade (task, completion) pairs in parallel. Order of results matches input order."""
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(lambda p: grade(p[0], p[1], sandbox), pairs))
