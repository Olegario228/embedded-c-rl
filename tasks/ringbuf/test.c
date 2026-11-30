#include "harness.h"
#include "task.h"

/* Reference model: plain array queue. */
typedef struct { uint8_t q[P_CAP]; int n; } ref_q;

static bool ref_push(ref_q *r, uint8_t b) {
    if (r->n < P_CAP) { r->q[r->n++] = b; return true; }
    if (P_OVERWRITE) {
        for (int i = 1; i < P_CAP; i++) r->q[i - 1] = r->q[i];
        r->q[P_CAP - 1] = b;
    }
    return false;
}

static bool ref_pop(ref_q *r, uint8_t *out) {
    if (r->n == 0) return false;
    *out = r->q[0];
    for (int i = 1; i < r->n; i++) r->q[i - 1] = r->q[i];
    r->n--;
    return true;
}

static void random_ops(int nops, int push_bias) {
    ringbuf_t rb; ref_q r = {{0}, 0};
    rb_init(&rb);
    for (int i = 0; i < nops; i++) {
        if ((int)(h_rand32() % 100u) < push_bias) {
            uint8_t b = (uint8_t)h_rand32();
            CHECK(rb_push(&rb, b) == ref_push(&r, b));
        } else {
            uint8_t a = 0xA5, e = 0xA5;
            bool ga = rb_pop(&rb, &a), ge = ref_pop(&r, &e);
            CHECK(ga == ge);
            CHECK(a == e);
        }
        CHECK(rb_count(&rb) == (uint16_t)r.n);
    }
}

static void run_tests(void) {
    /* empty */
    CASE_BEGIN();
    {
        ringbuf_t rb; uint8_t o = 0x5A;
        rb_init(&rb);
        CHECK(rb_count(&rb) == 0);
        CHECK(rb_pop(&rb, &o) == false);
        CHECK(o == 0x5A);
    }
    CASE_END();
    /* fill to capacity then drain in order */
    CASE_BEGIN();
    {
        ringbuf_t rb; rb_init(&rb);
        for (int i = 0; i < P_CAP; i++) CHECK(rb_push(&rb, (uint8_t)(i + 1)) == true);
        CHECK(rb_count(&rb) == P_CAP);
        for (int i = 0; i < P_CAP; i++) { uint8_t o = 0; CHECK(rb_pop(&rb, &o)); CHECK(o == (uint8_t)(i + 1)); }
        CHECK(rb_count(&rb) == 0);
    }
    CASE_END();
    /* behaviour when full */
    CASE_BEGIN();
    {
        ringbuf_t rb; ref_q r = {{0}, 0}; rb_init(&rb);
        for (int i = 0; i < 3 * P_CAP; i++) { uint8_t b = (uint8_t)(100 + i); CHECK(rb_push(&rb, b) == ref_push(&r, b)); }
        CHECK(rb_count(&rb) == (uint16_t)r.n);
        for (int i = 0; i < P_CAP; i++) {
            uint8_t a = 0, e = 0;
            CHECK(rb_pop(&rb, &a) == ref_pop(&r, &e));
            CHECK(a == e);
        }
    }
    CASE_END();
    /* wrap-around many times */
    CASE_BEGIN();
    {
        ringbuf_t rb; rb_init(&rb);
        for (int i = 0; i < 1000; i++) {
            uint8_t o = 0;
            CHECK(rb_push(&rb, (uint8_t)i));
            if (i % 2) { CHECK(rb_pop(&rb, &o)); CHECK(o == (uint8_t)(i - 1)); CHECK(rb_pop(&rb, &o)); CHECK(o == (uint8_t)i); }
        }
    }
    CASE_END();
    for (int k = 0; k < 6; k++) { CASE_BEGIN(); random_ops(500, 50); CASE_END(); }
    for (int k = 0; k < 6; k++) { CASE_BEGIN(); random_ops(500, 75); CASE_END(); }
    for (int k = 0; k < 4; k++) { CASE_BEGIN(); random_ops(500, 25); CASE_END(); }
}
