#include "harness.h"
#include "task.h"

static int16_t ref_q_mul(int16_t a, int16_t b) {
    int64_t p = (int64_t)a * (int64_t)b;
    if (P_ROUND) p += (int64_t)1 << (P_FRAC - 1);
    /* floor division by 2^FRAC without relying on implementation-defined shifts */
    int64_t d = (int64_t)1 << P_FRAC;
    int64_t q = p / d;
    if ((p % d != 0) && (p < 0)) q -= 1;
    if (q > 32767) q = 32767;
    if (q < -32768) q = -32768;
    return (int16_t)q;
}

static void run_tests(void) {
    const int16_t edges[] = {-32768, -32767, -16384, -2, -1, 0, 1, 2, 255, 256, 16384, 32767};
    const int ne = (int)(sizeof edges / sizeof edges[0]);
    for (int i = 0; i < ne; i++) {
        CASE_BEGIN();
        for (int j = 0; j < ne; j++) CHECK(q_mul(edges[i], edges[j]) == ref_q_mul(edges[i], edges[j]));
        CASE_END();
    }
    /* small magnitudes: exercises rounding and floor of negatives */
    for (int k = 0; k < 8; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 300; r++) {
            int16_t a = (int16_t)h_rand_range(-600, 600), b = (int16_t)h_rand_range(-600, 600);
            CHECK(q_mul(a, b) == ref_q_mul(a, b));
        }
        CASE_END();
    }
    for (int k = 0; k < 10; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 300; r++) {
            int16_t a = (int16_t)h_rand_range(-32768, 32767), b = (int16_t)h_rand_range(-32768, 32767);
            CHECK(q_mul(a, b) == ref_q_mul(a, b));
        }
        CASE_END();
    }
}
