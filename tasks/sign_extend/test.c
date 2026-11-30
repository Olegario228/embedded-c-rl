#include "harness.h"
#include "task.h"

static int64_t ref_sx(uint32_t x, unsigned bits) {
    uint64_t m = (bits >= 32) ? 0xFFFFFFFFULL : ((1ULL << bits) - 1);
    uint64_t v = (uint64_t)x & m;
    if (v & (1ULL << (bits - 1))) return (int64_t)v - (int64_t)(1ULL << bits);
    return (int64_t)v;
}

static void run_tests(void) {
    CASE_BEGIN();
    CHECK(sign_extend(0xFFFFF7FFu, 12) == 2047);
    CHECK(sign_extend(0x00000800u, 12) == -2048);
    CASE_END();
    /* every width: min, max, -1, 0 with garbage above */
    for (unsigned b = 1; b <= 32; b++) {
        CASE_BEGIN();
        uint32_t garbage = (b >= 32) ? 0 : (h_rand32() & ~(uint32_t)((1ULL << b) - 1));
        uint32_t mn = (uint32_t)(1ULL << (b - 1));
        uint32_t mx = (uint32_t)((1ULL << (b - 1)) - 1);
        uint32_t all = (uint32_t)((1ULL << b) - 1);
        uint32_t xs[4] = {mn, mx, all, 0};
        for (int i = 0; i < 4; i++) {
            uint32_t x = xs[i] | garbage;
            CHECK((int64_t)sign_extend(x, b) == ref_sx(x, b));
        }
        CASE_END();
    }
    for (int k = 0; k < 10; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 200; r++) {
            uint32_t x = h_rand32();
            unsigned b = (unsigned)h_rand_range(1, 32);
            CHECK((int64_t)sign_extend(x, b) == ref_sx(x, b));
        }
        CASE_END();
    }
}
