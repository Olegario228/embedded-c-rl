#include "harness.h"
#include "task.h"

static int64_t ref_map(int64_t x, int64_t a, int64_t b, int64_t c, int64_t d) {
    if (P_CLAMP) {
        int64_t lo = a < b ? a : b, hi = a < b ? b : a;
        if (x < lo) x = lo;
        if (x > hi) x = hi;
    }
    return (x - a) * (d - c) / (b - a) + c;
}

static void check_rand(int64_t span) {
    for (;;) {
        int64_t a = h_rand_range(-span, span), b;
        do { b = h_rand_range(-span, span); } while (b == a);
        int64_t c = h_rand_range(-span, span), d = h_rand_range(-span, span);
        int64_t lo = a < b ? a : b, hi = a < b ? b : a, w = hi - lo;
        int64_t x = h_rand_range(lo - w, hi + w);
        int64_t e = ref_map(x, a, b, c, d);
        if (e < INT32_MIN || e > INT32_MAX) continue; /* caller guarantee: result fits */
        CHECK((int64_t)map_range((int32_t)x, (int32_t)a, (int32_t)b, (int32_t)c, (int32_t)d) == e);
        return;
    }
}

static void run_tests(void) {
    CASE_BEGIN();
    CHECK(map_range(512, 0, 1023, 0, 255) == 127);
    CHECK(map_range(0, 0, 1023, 0, 255) == 0);
    CHECK(map_range(1023, 0, 1023, 0, 255) == 255);
    CHECK(map_range(10, 0, 100, 100, 0) == 90);
    CHECK(map_range(-7, 0, 10, 0, 3) == (int32_t)ref_map(-7, 0, 10, 0, 3));
    CASE_END();
    /* large ranges: needs 64-bit intermediates */
    CASE_BEGIN();
    CHECK(map_range(4000000, 0, 4000000, 0, 1000000) == 1000000);
    CHECK(map_range(3000000, 0, 4000000, -1000000, 1000000) == 500000);
    CASE_END();
    for (int k = 0; k < 8; k++) { CASE_BEGIN(); for (int r = 0; r < 200; r++) check_rand(1000); CASE_END(); }
    for (int k = 0; k < 8; k++) { CASE_BEGIN(); for (int r = 0; r < 200; r++) check_rand(1 << 20); CASE_END(); }
}
