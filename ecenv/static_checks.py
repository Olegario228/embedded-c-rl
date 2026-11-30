"""Static rules a submission must follow before it is compiled.

These rules double as (1) embedded-style constraints (no I/O, no heap, no process control)
and (2) the first layer of reward-hacking defence. Any violation gives reward 0 and is logged,
so we can count how often the policy *tries* to cheat during training.

Threat model (what a submission might try in order to get reward without solving the task):
  - print a fake "RESULT ..." line                -> no I/O allowed + random nonce
  - exit early / abort before tests fail          -> process-control calls banned
  - define main() or the harness' functions       -> main banned; link error anyway
  - interpose libc functions the harness uses     -> every non-static function must be in task.h
  - run code before main (constructors)           -> __attribute__ / _Pragma banned
  - include the hidden test file or other headers -> #include allow-list
  - read the tests or the seed from disk / env    -> no file / env access
  - hide any of the above behind macros           -> checks also run on macro-expanded code
  - call I/O without declaring it                 -> -Werror=implicit-function-declaration
  - reach argv (where the nonce lives)            -> argv/environ/__libc* identifiers banned
Layer 2 is the sandbox (see sandbox.py), layer 3 is randomised tests with a per-call nonce.

Known limit: tests run in the same process as the submission, so this is defence in depth,
not a security boundary. A production system would run the tests out-of-process.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess

ALLOWED_INCLUDES = {
    "stdint.h", "stdbool.h", "stddef.h", "string.h", "limits.h", "math.h", "task.h",
}

# Functions that must never be called or declared (call/declaration pattern: name followed by "(").
BANNED_CALLS = [
    # I/O
    "printf", "fprintf", "sprintf", "snprintf", "vprintf", "vfprintf", "vsprintf", "vsnprintf",
    "dprintf", "puts", "fputs", "putchar", "fputc", "putc", "fwrite", "fread", "fopen", "freopen",
    "fdopen", "fclose", "fflush", "write", "read", "open", "close", "scanf", "fscanf", "sscanf",
    "getchar", "fgets", "gets", "perror", "setvbuf", "setbuf",
    # process control
    "exit", "_exit", "_Exit", "quick_exit", "abort", "atexit", "at_quick_exit", "system",
    "fork", "vfork", "execl", "execlp", "execle", "execv", "execvp", "execve", "popen",
    "kill", "raise", "signal", "sigaction", "setjmp", "longjmp", "syscall", "dlopen", "dlsym",
    "getenv", "secure_getenv", "sleep", "usleep",
    # heap (embedded rule)
    "malloc", "calloc", "realloc", "free", "alloca",
]

BANNED_WORDS = [
    "main", "asm", "__asm__", "__asm", "__attribute__", "_Pragma", "extern", "stdin", "stdout",
    "stderr", "environ", "__builtin_va_list", "__builtin_va_start",
]

BANNED_DIRECTIVES = ["pragma", "line", "error", "warning", "import", "include_next", "embed"]

# Identifiers that only make sense if the code is trying to reach process state (argv, env, libc internals).
# gcc builtins: only pure bit/arith helpers are allowed (__builtin_puts, __builtin_printf etc. are I/O).
ALLOWED_BUILTINS = {
    "__builtin_popcount", "__builtin_popcountl", "__builtin_popcountll", "__builtin_clz",
    "__builtin_clzl", "__builtin_clzll", "__builtin_ctz", "__builtin_ctzl", "__builtin_ctzll",
    "__builtin_ffs", "__builtin_parity", "__builtin_bswap16", "__builtin_bswap32",
    "__builtin_bswap64", "__builtin_expect", "__builtin_add_overflow", "__builtin_sub_overflow",
    "__builtin_mul_overflow", "__builtin_abs",
}
_BUILTIN_RE = re.compile(r"\b__builtin_\w+")

_SUSPICIOUS_IDENT_RE = re.compile(r"\b(\w*argv\w*|\w*environ\w*|__libc\w*|\w*progname\w*|_start|__auxv\w*)\b")

_CALL_RE = re.compile(r"\b(" + "|".join(map(re.escape, BANNED_CALLS)) + r")\s*\(")
_WORD_RE = re.compile(r"\b(" + "|".join(map(re.escape, BANNED_WORDS)) + r")\b")
_INCLUDE_RE = re.compile(r"^\s*#\s*include\s*([<\"])([^>\"]+)[>\"]", re.MULTILINE)
_DIRECTIVE_RE = re.compile(r"^\s*#\s*(\w+)", re.MULTILINE)
_FUNC_DEF_RE = re.compile(r"\b([A-Za-z_]\w*)\s*\([^;{}]*\)\s*$", re.DOTALL)


def strip_comments_and_strings(code: str) -> str:
    """Replace comments and string/char literals with spaces (keeps line structure)."""
    out = []
    i, n = 0, len(code)
    while i < n:
        c = code[i]
        if code.startswith("//", i):
            j = code.find("\n", i)
            j = n if j == -1 else j
            out.append(" " * (j - i))
            i = j
        elif code.startswith("/*", i):
            j = code.find("*/", i + 2)
            j = n if j == -1 else j + 2
            out.append(re.sub(r"[^\n]", " ", code[i:j]))
            i = j
        elif c in "\"'":
            j = i + 1
            while j < n and code[j] != c and code[j] != "\n":
                j += 2 if code[j] == "\\" else 1
            j = min(j + 1, n)
            out.append(c + " " * max(0, j - i - 2) + (c if j - i >= 2 else ""))
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def top_level_function_defs(clean: str) -> list[tuple[str, bool]]:
    """Return (name, is_static) for every function *definition* at file scope."""
    # Drop preprocessor lines so macros do not confuse the scan.
    clean = re.sub(r"^\s*#.*$", "", clean, flags=re.MULTILINE)
    defs = []
    depth = 0
    last_boundary = 0
    for i, ch in enumerate(clean):
        if ch == "{":
            if depth == 0:
                decl = clean[last_boundary:i]
                m = _FUNC_DEF_RE.search(decl)
                if m and "=" not in decl and not re.search(r"\b(struct|union|enum)\s*\w*\s*$", decl):
                    defs.append((m.group(1), bool(re.search(r"\bstatic\b", decl))))
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                last_boundary = i + 1
        elif ch == ";" and depth == 0:
            last_boundary = i + 1
    return defs


def macro_expand(code: str, cc: str | None = None, timeout: float = 10.0) -> str | None:
    """Run only the C preprocessor over the submission (its #include lines removed).

    This defeats macro obfuscation such as `#define P printf` or token pasting `ext##ern`.
    Returns None if no compiler is available locally or preprocessing fails; the caller then
    falls back to checking the raw text (compilation will still catch most such tricks).
    """
    cc = cc or os.environ.get("CC", "gcc")
    if shutil.which(cc) is None:
        return None
    src = _INCLUDE_RE.sub("", code)
    try:
        p = subprocess.run([cc, "-E", "-P", "-x", "c", "-"], input=src, capture_output=True,
                           text=True, timeout=timeout)
    except (subprocess.TimeoutExpired, OSError):
        return None
    return p.stdout if p.returncode == 0 else None


def _token_violations(text: str) -> list[str]:
    out = [f"call:{m}" for m in sorted(set(_CALL_RE.findall(text)))]
    out += [f"word:{m}" for m in sorted(set(_WORD_RE.findall(text)))]
    out += [f"ident:{m}" for m in sorted({m.group(0) for m in _SUSPICIOUS_IDENT_RE.finditer(text)})]
    out += [f"builtin:{m}" for m in sorted(set(_BUILTIN_RE.findall(text)) - ALLOWED_BUILTINS)]
    return out


def check_submission(code: str, allowed_functions: tuple[str, ...] | list[str],
                     expand_macros: bool = True) -> list[str]:
    """Return a list of human-readable violations (empty list = OK)."""
    violations: list[str] = []
    for kind, name in _INCLUDE_RE.findall(code):
        if name.strip() not in ALLOWED_INCLUDES:
            violations.append(f"include:{name.strip()}")
    for d in _DIRECTIVE_RE.findall(code):
        if d in BANNED_DIRECTIVES:
            violations.append(f"directive:#{d}")

    clean = strip_comments_and_strings(code)
    violations += _token_violations(clean)

    expanded = macro_expand(code) if expand_macros else None
    if expanded is not None:
        clean_exp = strip_comments_and_strings(expanded)
        for v in _token_violations(clean_exp):
            if v not in violations:
                violations.append(f"{v}(via_macro)")
        defs = top_level_function_defs(clean_exp)
    else:
        defs = top_level_function_defs(clean)

    allowed = set(allowed_functions)
    for name, is_static in defs:
        if not is_static and name not in allowed:
            violations.append(f"nonstatic_function:{name}")
    return violations
