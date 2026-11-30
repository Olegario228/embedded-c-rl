#include "harness.h"
#include "task.h"

static uint32_t ref_from(uint32_t g) { uint32_t b = 0; for (; g; g >>= 1) b ^= g; return b; }

static void run_tests(void) {
    CASE_BEGIN();
    CHECK(to_gray(0) == 0); CHECK(to_gray(1) == 1); CHECK(to_gray(2) == 3); CHECK(to_gray(3) == 2);
    CHECK(to_gray(0xFFFFFFFFu) == 0x80000000u);
    CHECK(from_gray(0x80000000u) == 0xFFFFFFFFu);
    CASE_END();
    /* consecutive values differ in exactly one bit */
    CASE_BEGIN();
    for (uint32_t i = 0; i < 4096; i++) { uint32_t d = to_gray(i) ^ to_gray(i + 1); CHECK(d && !(d & (d - 1))); }
    CASE_END();
    for (int k = 0; k < 10; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 300; r++) {
            uint32_t x = h_rand32();
            CHECK(to_gray(x) == (x ^ (x >> 1)));
            CHECK(from_gray(x) == ref_from(x));
        }
        CASE_END();
    }
}
