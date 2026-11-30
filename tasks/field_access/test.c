#include "harness.h"
#include "task.h"

#define TMASK ((uint64_t)((1ULL << P_BITS) - 1))

static uint64_t wmask(unsigned w) { return w >= 64 ? ~0ULL : ((1ULL << w) - 1); }
static uint64_t ref_read(uint64_t reg, unsigned s, unsigned w) { return (reg >> s) & wmask(w); }
static uint64_t ref_write(uint64_t reg, unsigned s, unsigned w, uint64_t v) {
    uint64_t m = wmask(w) << s;
    return ((reg & ~m) | ((v << s) & m)) & TMASK;
}

static void check_one(uint64_t reg, unsigned s, unsigned w, uint64_t v) {
    CHECK((uint64_t)field_read((P_T)reg, s, w) == ref_read(reg, s, w));
    CHECK((uint64_t)field_write((P_T)reg, s, w, (P_T)v) == ref_write(reg, s, w, v));
}

static void run_tests(void) {
    /* full-width field */
    CASE_BEGIN();
    for (int r = 0; r < 50; r++) check_one(h_rand32() & TMASK, 0, P_BITS, h_rand32() & TMASK);
    CASE_END();
    /* single-bit fields at every position */
    CASE_BEGIN();
    for (unsigned s = 0; s < P_BITS; s++) {
        check_one(h_rand32() & TMASK, s, 1, 0);
        check_one(h_rand32() & TMASK, s, 1, 1);
    }
    CASE_END();
    /* top-aligned fields */
    CASE_BEGIN();
    for (unsigned w = 1; w <= P_BITS; w++) check_one(h_rand32() & TMASK, P_BITS - w, w, h_rand32() & TMASK);
    CASE_END();
    /* value wider than the field must be masked */
    CASE_BEGIN();
    for (int r = 0; r < 50; r++) {
        unsigned w = (unsigned)h_rand_range(1, P_BITS - 1);
        unsigned s = (unsigned)h_rand_range(0, P_BITS - w);
        check_one(h_rand32() & TMASK, s, w, TMASK);
    }
    CASE_END();
    for (int k = 0; k < 16; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 100; r++) {
            unsigned w = (unsigned)h_rand_range(1, P_BITS);
            unsigned s = (unsigned)h_rand_range(0, P_BITS - w);
            check_one(h_rand32() & TMASK, s, w, h_rand32() & TMASK);
        }
        CASE_END();
    }
}
