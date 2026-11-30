#include "harness.h"
#include "task.h"

#define TMAX ((int64_t)((1ULL << (P_BITS - 1)) - 1))
#define TMIN (-TMAX - 1)

static int64_t sat(int64_t v) { return v > TMAX ? TMAX : (v < TMIN ? TMIN : v); }

static void check_pair(int64_t a, int64_t b) {
    CHECK((int64_t)sat_add((P_T)a, (P_T)b) == sat(a + b));
    CHECK((int64_t)sat_sub((P_T)a, (P_T)b) == sat(a - b));
}

static void run_tests(void) {
    const int64_t edges[] = {TMIN, TMIN + 1, -1, 0, 1, TMAX - 1, TMAX};
    const int ne = (int)(sizeof edges / sizeof edges[0]);
    for (int i = 0; i < ne; i++) {
        CASE_BEGIN();
        for (int j = 0; j < ne; j++) check_pair(edges[i], edges[j]);
        CASE_END();
    }
    /* near-overflow random pairs */
    for (int k = 0; k < 10; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 200; r++) {
            int64_t a = h_rand_range(TMAX / 2, TMAX), b = h_rand_range(TMAX / 2, TMAX);
            check_pair(a, b); check_pair(-a, -b); check_pair(a, -b); check_pair(-a - 1, b);
        }
        CASE_END();
    }
    /* uniform random pairs */
    for (int k = 0; k < 10; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 200; r++) check_pair(h_rand_range(TMIN, TMAX), h_rand_range(TMIN, TMAX));
        CASE_END();
    }
}
