#include "harness.h"
#include "task.h"

static uint8_t ref_crc8(const uint8_t *d, size_t n) {
    uint8_t c = (uint8_t)P_INIT;
    for (size_t i = 0; i < n; i++) {
        c ^= d[i];
        for (int b = 0; b < 8; b++) c = (c & 0x80) ? (uint8_t)((c << 1) ^ P_POLY) : (uint8_t)(c << 1);
    }
    return c;
}

static void run_tests(void) {
    static uint8_t buf[512];

    CASE_BEGIN(); CHECK(crc8(buf, 0) == (uint8_t)P_INIT); CASE_END();

    {
        static const uint8_t s[] = "123456789";
        CASE_BEGIN(); CHECK(crc8(s, 9) == ref_crc8(s, 9)); CASE_END();
    }

    CASE_BEGIN();
    for (int i = 0; i < 256; i++) { uint8_t b = (uint8_t)i; CHECK(crc8(&b, 1) == ref_crc8(&b, 1)); }
    CASE_END();

    for (int k = 0; k < 20; k++) {
        size_t n = (size_t)h_rand_range(1, 300);
        h_rand_bytes(buf, n);
        CASE_BEGIN(); CHECK(crc8(buf, n) == ref_crc8(buf, n)); CASE_END();
    }

    /* must not read past len */
    CASE_BEGIN();
    h_rand_bytes(buf, 16);
    {
        uint8_t a = crc8(buf, 8);
        buf[8] ^= 0xFF;
        CHECK(a == crc8(buf, 8));
    }
    CASE_END();
}
