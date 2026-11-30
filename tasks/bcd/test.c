#include "harness.h"
#include "task.h"

static void run_tests(void) {
    CASE_BEGIN(); CHECK(bin_to_bcd(59) == 0x59); CHECK(bcd_to_bin(0x23) == 23); CASE_END();
    for (int tens = 0; tens < 10; tens++) {
        CASE_BEGIN();
        for (int ones = 0; ones < 10; ones++) {
            int v = tens * 10 + ones;
            uint8_t b = (uint8_t)((tens << 4) | ones);
            CHECK(bin_to_bcd((uint8_t)v) == b);
            CHECK(bcd_to_bin(b) == v);
        }
        CASE_END();
    }
}
