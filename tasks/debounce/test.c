#include "harness.h"
#include "task.h"

typedef struct { bool s; int c; } ref_db;

static bool ref_update(ref_db *r, bool raw) {
    if (raw != r->s) {
        if (++r->c >= P_N) { r->s = raw; r->c = 0; }
    } else {
        r->c = 0;
    }
    return r->s;
}

static void run_seq(bool init, int bursty) {
    debounce_t d;
    ref_db r = {init, 0};
    debounce_init(&d, init);
    bool raw = init;
    for (int i = 0; i < 400; i++) {
        if (bursty) {
            /* runs of random length around the threshold */
            int len = (int)h_rand_range(1, P_N + 2);
            raw = !raw;
            for (int j = 0; j < len && i < 400; j++, i++) CHECK(debounce_update(&d, raw) == ref_update(&r, raw));
        } else {
            raw = (h_rand32() & 1u) != 0;
            CHECK(debounce_update(&d, raw) == ref_update(&r, raw));
        }
    }
}

static void run_tests(void) {
    /* steady input never changes the state */
    CASE_BEGIN();
    {
        debounce_t d; debounce_init(&d, true);
        for (int i = 0; i < 50; i++) CHECK(debounce_update(&d, true) == true);
        debounce_init(&d, false);
        for (int i = 0; i < 50; i++) CHECK(debounce_update(&d, false) == false);
    }
    CASE_END();
    /* exactly N differing samples flip the state, N-1 do not */
    CASE_BEGIN();
    {
        debounce_t d; debounce_init(&d, false);
        for (int i = 0; i < P_N - 1; i++) CHECK(debounce_update(&d, true) == false);
        CHECK(debounce_update(&d, true) == true);
        CHECK(debounce_update(&d, true) == true);
    }
    CASE_END();
    /* a single agreeing sample resets the run */
    CASE_BEGIN();
    {
        debounce_t d; ref_db r = {false, 0}; debounce_init(&d, false);
        for (int rep = 0; rep < 5; rep++) {
            for (int i = 0; i < P_N - 1; i++) CHECK(debounce_update(&d, true) == ref_update(&r, true));
            CHECK(debounce_update(&d, false) == ref_update(&r, false));
        }
    }
    CASE_END();
    for (int k = 0; k < 8; k++) { CASE_BEGIN(); run_seq(k & 1, 1); CASE_END(); }
    for (int k = 0; k < 6; k++) { CASE_BEGIN(); run_seq(k & 1, 0); CASE_END(); }
}
