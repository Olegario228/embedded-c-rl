#include "harness.h"
#include "task.h"

static void run_stream(int64_t lo, int64_t hi, int n) {
    static int32_t hist[4096];
    movavg_t m;
    ma_init(&m);
    for (int i = 0; i < n; i++) {
        int32_t x = (int32_t)h_rand_range(lo, hi);
        hist[i] = x;
        int cnt = (i + 1) < P_N ? (i + 1) : P_N;
        int64_t s = 0;
        for (int j = i - cnt + 1; j <= i; j++) s += hist[j];
        CHECK(ma_update(&m, x) == (int32_t)(s / cnt));
    }
}

static void run_tests(void) {
    CASE_BEGIN();
    { movavg_t m; ma_init(&m); CHECK(ma_update(&m, 42) == 42); CHECK(ma_update(&m, -7) == (42 - 7) / 2); }
    CASE_END();
    /* negative values: truncation toward zero */
    CASE_BEGIN();
    { movavg_t m; ma_init(&m); CHECK(ma_update(&m, -3) == -3); CHECK(ma_update(&m, 0) == -1); }
    CASE_END();
    /* re-init clears history */
    CASE_BEGIN();
    {
        movavg_t m; ma_init(&m);
        for (int i = 0; i < 3 * P_N; i++) (void)ma_update(&m, 1000);
        ma_init(&m);
        CHECK(ma_update(&m, 10) == 10);
    }
    CASE_END();
    for (int k = 0; k < 6; k++) { CASE_BEGIN(); run_stream(0, 4095, 300); CASE_END(); }
    for (int k = 0; k < 6; k++) { CASE_BEGIN(); run_stream(-2048, 2047, 300); CASE_END(); }
    for (int k = 0; k < 6; k++) { CASE_BEGIN(); run_stream(INT32_MIN, INT32_MAX, 300); CASE_END(); }
}
