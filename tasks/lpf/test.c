#include "harness.h"
#include "task.h"

static int64_t floor_div_pow2(int64_t v, int k) {
    int64_t d = (int64_t)1 << k;
    int64_t q = v / d;
    if ((v % d != 0) && (v < 0)) q -= 1;
    return q;
}

static void run_stream(int64_t lo, int64_t hi, int n) {
    lpf_t f;
    int64_t y = h_rand_range(lo, hi);
    lpf_init(&f, (int32_t)y);
    for (int i = 0; i < n; i++) {
        int64_t x = h_rand_range(lo, hi);
        y = y + floor_div_pow2(x - y, P_K);
        CHECK((int64_t)lpf_update(&f, (int32_t)x) == y);
    }
}

static void run_tests(void) {
    /* step response from 0 to 1000 */
    CASE_BEGIN();
    {
        lpf_t f; int64_t y = 0; lpf_init(&f, 0);
        for (int i = 0; i < 100; i++) { y += floor_div_pow2(1000 - y, P_K); CHECK(lpf_update(&f, 1000) == y); }
    }
    CASE_END();
    /* negative step: exercises floor of negative differences */
    CASE_BEGIN();
    {
        lpf_t f; int64_t y = 1000; lpf_init(&f, 1000);
        for (int i = 0; i < 100; i++) { y += floor_div_pow2(-1000 - y, P_K); CHECK(lpf_update(&f, -1000) == y); }
    }
    CASE_END();
    for (int k = 0; k < 8; k++) { CASE_BEGIN(); run_stream(-50, 50, 300); CASE_END(); }
    for (int k = 0; k < 8; k++) { CASE_BEGIN(); run_stream(-(1 << 24), 1 << 24, 300); CASE_END(); }
}
