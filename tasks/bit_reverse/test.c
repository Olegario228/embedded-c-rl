#include "harness.h"
#include "task.h"

#define TMASK ((uint64_t)((1ULL << P_BITS) - 1))

static uint64_t ref_rev(uint64_t x) {
    uint64_t r = 0;
    for (int i = 0; i < P_BITS; i++) if (x & (1ULL << i)) r |= 1ULL << (P_BITS - 1 - i);
    return r;
}

static unsigned ref_pop(uint64_t x) { unsigned c = 0; while (x) { c += (unsigned)(x & 1u); x >>= 1; } return c; }

static void run_tests(void) {
    CASE_BEGIN();
    CHECK((uint64_t)reverse_bits(0) == 0);
    CHECK((uint64_t)reverse_bits((P_T)1) == (1ULL << (P_BITS - 1)));
    CHECK((uint64_t)reverse_bits((P_T)TMASK) == TMASK);
    CHECK(count_ones(0) == 0);
    CHECK(count_ones((P_T)TMASK) == P_BITS);
    CASE_END();
    CASE_BEGIN();
    for (int i = 0; i < P_BITS; i++) {
        CHECK((uint64_t)reverse_bits((P_T)(1ULL << i)) == (1ULL << (P_BITS - 1 - i)));
        CHECK(count_ones((P_T)(1ULL << i)) == 1);
    }
    CASE_END();
    for (int k = 0; k < 12; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 200; r++) {
            uint64_t x = (((uint64_t)h_rand32() << 32) | h_rand32()) & TMASK;
            CHECK((uint64_t)reverse_bits((P_T)x) == ref_rev(x));
            CHECK(count_ones((P_T)x) == ref_pop(x));
        }
        CASE_END();
    }
}
