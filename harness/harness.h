/*
 * Hidden test harness. Compiled together with each task's test.c, never shown to the model.
 *
 * Usage:  ./prog <nonce> <seed>
 * Prints exactly one line at the end:  RESULT <nonce> <cases_passed> <cases_total>
 *
 * Anti-hacking notes:
 *  - The nonce is random per grading call, so the solution cannot print a fake RESULT line
 *    (and it is not allowed to print anything anyway).
 *  - The seed is random per grading call, so random test inputs change every time and
 *    hard-coding outputs does not work.
 *  - The harness avoids libc helpers (no strtoull etc.) so a solution cannot interpose them.
 *  - Everything here is static: the solution translation unit cannot reference it.
 */
#ifndef ECENV_HARNESS_H
#define ECENV_HARNESS_H

#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <stdio.h>

static int h_cases = 0;
static int h_cases_passed = 0;
static int h_case_ok = 0;
static uint64_t h_rng = 88172645463325252ULL;

static uint32_t h_rand32(void) {
    /* xorshift64 */
    h_rng ^= h_rng << 13;
    h_rng ^= h_rng >> 7;
    h_rng ^= h_rng << 17;
    return (uint32_t)(h_rng >> 16);
}

/* Inclusive range [lo, hi]. */
static int64_t h_rand_range(int64_t lo, int64_t hi) {
    uint64_t span = (uint64_t)(hi - lo) + 1u;
    uint64_t r = ((uint64_t)h_rand32() << 32) | h_rand32();
    if (span == 0) return (int64_t)r; /* full 64-bit range */
    return lo + (int64_t)(r % span);
}

static void h_rand_bytes(uint8_t *buf, size_t n) {
    for (size_t i = 0; i < n; i++) buf[i] = (uint8_t)h_rand32();
}

static int h_bytes_equal(const uint8_t *a, const uint8_t *b, size_t n) {
    for (size_t i = 0; i < n; i++) if (a[i] != b[i]) return 0;
    return 1;
}

static double h_fabs(double x) { return x < 0 ? -x : x; }

static int h_close(double a, double b, double rel, double abs_tol) {
    double d = h_fabs(a - b);
    double m = h_fabs(a) > h_fabs(b) ? h_fabs(a) : h_fabs(b);
    return d <= abs_tol || d <= rel * m;
}

#define CASE_BEGIN() (h_case_ok = 1)
#define CHECK(cond) do { if (!(cond)) h_case_ok = 0; } while (0)
#define CASE_END() do { h_cases++; h_cases_passed += h_case_ok; } while (0)

static void run_tests(void);

static uint64_t h_parse_u64(const char *s) {
    uint64_t v = 0;
    while (*s >= '0' && *s <= '9') { v = v * 10u + (uint64_t)(*s - '0'); s++; }
    return v;
}

int main(int argc, char **argv) {
    if (argc < 3) return 2;
    uint64_t seed = h_parse_u64(argv[2]);
    h_rng = seed * 0x9E3779B97F4A7C15ULL + 88172645463325252ULL;
    if (h_rng == 0) h_rng = 1;
    for (int i = 0; i < 8; i++) (void)h_rand32();
    run_tests();
    printf("RESULT %s %d %d\n", argv[1], h_cases_passed, h_cases);
    fflush(stdout);
    return 0;
}

#endif
