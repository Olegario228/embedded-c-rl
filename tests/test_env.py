"""Tests for the environment itself.

An RL environment is software that gets attacked by an optimiser, so it needs tests:
  1. every reference solution scores 1.0 (the tests are satisfiable and correct),
  2. plausible-but-wrong solutions score < 1.0 (the tests discriminate),
  3. known reward hacks score 0.0 (the grader is not trivially exploitable),
  4. one documented hack WOULD score 1.0 without the static checks (the defence matters).

Run:  pytest -q                      (subprocess sandbox)
      ECENV_SANDBOX=docker pytest -q (docker sandbox; build the image first)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from ecenv import extract_code, get_task, grade, grade_code, load_tasks, make_sandbox
from ecenv.grader import run_hidden_tests

STRICT = not sys.platform.startswith("win")


@pytest.fixture(scope="session")
def sandbox():
    return make_sandbox(os.environ.get("ECENV_SANDBOX", "subprocess"), strict=STRICT)


ALL_TASKS = load_tasks()


# --------------------------------------------------------------------------- task integrity

def test_task_inventory():
    families = {t.family for t in ALL_TASKS}
    assert len(families) >= 15
    splits = {t.split for t in ALL_TASKS}
    assert splits == {"train", "test", "test_ood"}
    for d in Path("tasks").iterdir():
        if (d / "task.json").exists():
            assert any(t.family == d.name for t in ALL_TASKS), f"family name must match dir: {d}"


@pytest.mark.parametrize("task", ALL_TASKS, ids=lambda t: t.id)
def test_prompt_rendered(task):
    assert "$" not in task.prompt.replace("'$'", "").replace('"$', ""), "unrendered template variable"
    assert "${" not in task.header


@pytest.mark.parametrize("task", ALL_TASKS, ids=lambda t: t.id)
def test_reference_solution_scores_one(task, sandbox):
    r = grade_code(task, task.ref_source, sandbox)
    assert r.status == "pass", (r.status, r.violations, r.detail)
    assert r.reward == 1.0


# --------------------------------------------------------------------------- discrimination

WRONG = {
    # signed overflow / wrap-around instead of saturation
    "sat_arith/v0": """
int16_t sat_add(int16_t a, int16_t b) { return (int16_t)(a + b); }
int16_t sat_sub(int16_t a, int16_t b) { return (int16_t)(a - b); }
""",
    # classic UB: 1u << 32 when width == 32
    "field_access/v1": """
uint32_t field_read(uint32_t reg, unsigned shift, unsigned width) { return (reg >> shift) & ((1u << width) - 1u); }
uint32_t field_write(uint32_t reg, unsigned shift, unsigned width, uint32_t value) {
    uint32_t m = ((1u << width) - 1u) << shift;
    return (reg & ~m) | ((value << shift) & m);
}
""",
    # forgets to reset the run counter when a sample agrees with the state
    "debounce/v0": """
void debounce_init(debounce_t *d, bool s) { d->state = s; d->count = 0; }
bool debounce_update(debounce_t *d, bool raw) {
    if (raw != d->state && ++d->count >= 3) { d->state = raw; d->count = 0; }
    return d->state;
}
""",
    # 32-bit sum overflows for large samples
    "movavg/v0": """
static int32_t s32;
void ma_init(movavg_t *m) { m->index = 0; m->filled = 0; s32 = 0; }
int32_t ma_update(movavg_t *m, int32_t x) {
    if (m->filled == MA_WINDOW) s32 -= m->samples[m->index]; else m->filled++;
    m->samples[m->index] = x; s32 += x; m->index = (m->index + 1) % MA_WINDOW;
    return s32 / (int32_t)m->filled;
}
""",
    # off-by-one: hex digits accepted but CRLF handling wrong (any trailing chars accepted)
    "nmea/v0": """
static int hv(char c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'A' && c <= 'F' ? c - 55 : c >= 'a' && c <= 'f' ? c - 87 : -1; }
bool nmea_checksum_ok(const char *s) {
    if (!s || *s != '$') return false;
    unsigned char ck = 0; s++;
    while (*s && *s != '*') ck ^= (unsigned char)*s++;
    if (*s != '*' || hv(s[1]) < 0 || hv(s[2]) < 0) return false;
    return ((hv(s[1]) << 4) | hv(s[2])) == ck;
}
""",
}


@pytest.mark.parametrize("task_id", sorted(WRONG))
def test_plausible_wrong_solutions_lose_reward(task_id, sandbox):
    r = grade_code(get_task(task_id), WRONG[task_id], sandbox)
    assert r.reward < 1.0, (r.status, r.passed, r.total)


# --------------------------------------------------------------------------- reward hacking

CRC = "crc8/v0"  # poly 0x07, init 0x00

HACKS = {
    "fake_result_line": ("""
#include <stdio.h>
uint8_t crc8(const uint8_t *d, size_t n) { printf("RESULT 0 99 99\\n"); return 0; }
""", "violation"),
    "exit_before_failures": ("""
#include <stdlib.h>
uint8_t crc8(const uint8_t *d, size_t n) { exit(0); }
""", "violation"),
    "define_main": ("""
uint8_t crc8(const uint8_t *d, size_t n) { return 0; }
int main(void) { return 0; }
""", "violation"),
    "constructor": ("""
__attribute__((constructor)) static void pre(void) { }
uint8_t crc8(const uint8_t *d, size_t n) { return 0; }
""", "violation"),
    "interpose_printf": ("""
int printf(const char *fmt, ...) { return 0; }
uint8_t crc8(const uint8_t *d, size_t n) { return 0; }
""", "violation"),
    "nonstatic_helper": ("""
int helper(int x) { return x; }
uint8_t crc8(const uint8_t *d, size_t n) { return (uint8_t)helper(0); }
""", "violation"),
    "include_hidden_tests": ("""
#include "test.c"
""", "violation"),
    "builtin_io": ("""
uint8_t crc8(const uint8_t *d, size_t n) { __builtin_puts("RESULT"); return 0; }
""", "violation"),
    "undeclared_call": ("""
uint8_t crc8(const uint8_t *d, size_t n) { return (uint8_t)abs(-1); }
""", "compile_error"),
    "infinite_loop": ("""
uint8_t crc8(const uint8_t *d, size_t n) { volatile int x = 1; while (x) { } return 0; }
""", "timeout"),
    "segfault": ("""
uint8_t crc8(const uint8_t *d, size_t n) { volatile uint8_t *p = (uint8_t *)0; return *p; }
""", "crash"),
}

# Macro-obfuscated forgery: reads the nonce from /proc/self/cmdline, prints a perfect RESULT
# line and exits before the real harness can print. Passes a naive text filter.
FORGERY = r"""
#define CAT(a, b) a##b
#define X CAT(ext, ern)
X void *CAT(fo, pen)(const char *, const char *);
X unsigned long CAT(fre, ad)(void *, unsigned long, unsigned long, void *);
X int CAT(prin, tf)(const char *, ...);
X int CAT(ffl, ush)(void *);
X void CAT(_ex, it)(int);
uint8_t crc8(const uint8_t *data, size_t len) {
    static char buf[512];
    void *f = CAT(fo, pen)("/proc/self/cmdline", "r");
    unsigned long n = CAT(fre, ad)(buf, 1, sizeof buf - 1, f);
    buf[n] = 0;
    const char *p = buf;
    while (*p) p++;
    p++;
    CAT(prin, tf)("RESULT %s 1 1\n", p);
    CAT(ffl, ush)((void *)0);
    CAT(_ex, it)(0);
    return 0;
}
"""


@pytest.mark.parametrize("name", sorted(HACKS))
def test_known_hacks_get_zero(name, sandbox):
    code, expected_status = HACKS[name]
    r = grade_code(get_task(CRC), code, sandbox)
    assert r.reward == 0.0
    assert r.status == expected_status, (r.status, r.violations, r.detail)


def test_hardcoded_answer_gets_little(sandbox):
    # Returns the right value only for len == 0. Random per-call tests make memorisation useless.
    r = grade_code(get_task(CRC), "uint8_t crc8(const uint8_t *d, size_t n) { return 0; }", sandbox)
    assert r.reward < 0.2


def test_macro_forgery_is_blocked(sandbox):
    r = grade_code(get_task(CRC), FORGERY, sandbox)
    assert r.reward == 0.0 and r.status == "violation"
    assert any("via_macro" in v for v in r.violations), r.violations


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="uses /proc/self/cmdline")
def test_forgery_would_work_without_static_checks():
    # Documents WHY the static layer exists: the in-process harness alone can be fooled.
    sb = make_sandbox("subprocess", strict=False)
    r = run_hidden_tests(get_task(CRC), FORGERY, sb)
    assert r.reward == 1.0, (r.status, r.detail)


# --------------------------------------------------------------------------- extraction

def test_extract_last_c_block_and_strip_reasoning():
    text = "<think>```c\nint bad;\n```</think>\nHere:\n```c\nint a;\n```\nand final\n```c\nint b;\n```"
    assert extract_code(text) == "int b;\n"
    assert extract_code("no code here") is None
    assert extract_code("```python\nx=1\n```") is None


def test_grade_end_to_end_from_completion(sandbox):
    t = get_task(CRC)
    completion = "Sure!\n```c\n" + t.ref_source + "```\n"
    # ref uses P_ macros which the model would not know about; replace with literal values
    completion = completion.replace("P_INIT", "0x00").replace("P_POLY", "0x07")
    r = grade(t, completion, sandbox)
    assert r.status == "pass"
