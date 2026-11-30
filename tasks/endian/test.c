#include "harness.h"
#include "task.h"

#define NB (P_BITS / 8)

static uint64_t rand_val(void) {
    uint64_t v = ((uint64_t)h_rand32() << 32) | h_rand32();
    return P_BITS == 64 ? v : (v & ((1ULL << P_BITS) - 1));
}

static void ref_store(uint8_t *p, uint64_t v) {
    for (int i = 0; i < NB; i++) {
        int sh = P_BIG ? 8 * (NB - 1 - i) : 8 * i;
        p[i] = (uint8_t)(v >> sh);
    }
}

static void run_tests(void) {
    uint8_t buf[32], exp[32];
    for (int k = 0; k < 12; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 50; r++) {
            uint64_t v = rand_val();
            int off = (int)h_rand_range(0, 7); /* includes unaligned offsets */
            h_rand_bytes(buf, sizeof buf);
            for (size_t i = 0; i < sizeof buf; i++) exp[i] = buf[i];
            ref_store(exp + off, v);
            store_u(buf + off, (P_T)v);
            CHECK(h_bytes_equal(buf, exp, sizeof buf)); /* exact bytes, no overrun */
        }
        CASE_END();
    }
    for (int k = 0; k < 12; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 50; r++) {
            uint64_t v = rand_val();
            int off = (int)h_rand_range(0, 7);
            h_rand_bytes(buf, sizeof buf);
            ref_store(buf + off, v);
            CHECK((uint64_t)load_u(buf + off) == v);
        }
        CASE_END();
    }
    /* round trip with edge values */
    CASE_BEGIN();
    {
        const uint64_t edges[] = {0, 1, 0x80, 0xFF, 0x0102030405060708ULL, ~0ULL};
        for (int i = 0; i < 6; i++) {
            uint64_t v = P_BITS == 64 ? edges[i] : (edges[i] & ((1ULL << P_BITS) - 1));
            store_u(buf + 3, (P_T)v);
            CHECK((uint64_t)load_u(buf + 3) == v);
            ref_store(exp, v);
            CHECK(h_bytes_equal(buf + 3, exp, NB));
        }
    }
    CASE_END();
}
