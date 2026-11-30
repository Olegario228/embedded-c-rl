#include "harness.h"
#include "task.h"

static uint16_t ref_crc16(const uint8_t *d, size_t n) {
    uint16_t c = (uint16_t)P_INIT;
    for (size_t i = 0; i < n; i++) {
        c ^= (uint16_t)(d[i] << 8);
        for (int b = 0; b < 8; b++) c = (c & 0x8000u) ? (uint16_t)((c << 1) ^ P_POLY) : (uint16_t)(c << 1);
    }
    return (uint16_t)(c ^ P_XOROUT);
}

static void run_tests(void) {
    static uint8_t buf[512];

    CASE_BEGIN(); CHECK(crc16(buf, 0) == (uint16_t)(P_INIT ^ P_XOROUT)); CASE_END();

    {
        static const uint8_t s[] = "123456789";
        CASE_BEGIN(); CHECK(crc16(s, 9) == ref_crc16(s, 9)); CASE_END();
    }

    CASE_BEGIN();
    for (int i = 0; i < 256; i++) { uint8_t b = (uint8_t)i; CHECK(crc16(&b, 1) == ref_crc16(&b, 1)); }
    CASE_END();

    for (int k = 0; k < 20; k++) {
        size_t n = (size_t)h_rand_range(1, 300);
        h_rand_bytes(buf, n);
        CASE_BEGIN(); CHECK(crc16(buf, n) == ref_crc16(buf, n)); CASE_END();
    }

    CASE_BEGIN();
    h_rand_bytes(buf, 16);
    {
        uint16_t a = crc16(buf, 8);
        buf[8] ^= 0xFF;
        CHECK(a == crc16(buf, 8));
    }
    CASE_END();
}
