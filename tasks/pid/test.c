#include "harness.h"
#include "task.h"

typedef struct { double integral, prev; int first; } ref_state;

static float frand(double lo, double hi) {
    return (float)(lo + (hi - lo) * (double)h_rand32() / 4294967295.0);
}

static double ref_step(const pid_ctrl_t *g, ref_state *s, float sp, float meas, float dt) {
    float err = sp - meas;
    float integ = (float)s->integral + err * dt;
    if (integ > g->i_max) integ = g->i_max;
    if (integ < g->i_min) integ = g->i_min;
    s->integral = integ;
    float deriv = 0.0f;
    if (!s->first) deriv = P_DOM ? -(meas - (float)s->prev) / dt : (err - (float)s->prev) / dt;
    s->prev = P_DOM ? meas : err;
    s->first = 0;
    float out = g->kp * err + g->ki * integ + g->kd * deriv;
    if (out > g->out_max) out = g->out_max;
    if (out < g->out_min) out = g->out_min;
    return out;
}

static void setup(pid_ctrl_t *p, float kp, float ki, float kd, float omin, float omax, float imin, float imax) {
    p->kp = kp; p->ki = ki; p->kd = kd;
    p->out_min = omin; p->out_max = omax; p->i_min = imin; p->i_max = imax;
    p->integral = 123.0f; p->prev = -55.0f; p->first = 0; /* garbage that pid_init must reset */
}

static void run_closed_loop(int steps) {
    pid_ctrl_t p; ref_state s = {0, 0, 1};
    setup(&p, frand(0, 5), frand(0, 2), frand(0, 0.5), -100.0f, 100.0f, -20.0f, 20.0f);
    pid_ctrl_t g = p;
    pid_init(&p);
    float y = frand(-5, 5), sp = frand(-10, 10);
    for (int i = 0; i < steps; i++) {
        if (i % 40 == 0) sp = frand(-10, 10);
        float dt = frand(0.005, 0.05);
        float u = pid_step(&p, sp, y, dt);
        double e = ref_step(&g, &s, sp, y, dt);
        CHECK(h_close(u, e, 1e-4, 1e-4));
        /* first-order plant driven by the reference output, so both controllers see the same trajectory */
        y += (float)(dt * (-0.5 * y + e));
    }
}

static void run_tests(void) {
    /* gains and limits survive pid_init; first call has no derivative */
    CASE_BEGIN();
    {
        pid_ctrl_t p; setup(&p, 2.0f, 0.5f, 1.0f, -10.0f, 10.0f, -3.0f, 3.0f);
        pid_init(&p);
        CHECK(p.kp == 2.0f && p.ki == 0.5f && p.kd == 1.0f);
        CHECK(p.out_min == -10.0f && p.out_max == 10.0f && p.i_min == -3.0f && p.i_max == 3.0f);
        float u = pid_step(&p, 1.0f, 0.0f, 0.1f); /* 2*1 + 0.5*0.1 + 0 */
        CHECK(h_close(u, 2.05, 1e-5, 1e-5));
    }
    CASE_END();
    /* output clamping */
    CASE_BEGIN();
    {
        pid_ctrl_t p; setup(&p, 100.0f, 0.0f, 0.0f, -10.0f, 10.0f, -1.0f, 1.0f);
        pid_init(&p);
        CHECK(pid_step(&p, 5.0f, 0.0f, 0.01f) == 10.0f);
        CHECK(pid_step(&p, -5.0f, 0.0f, 0.01f) == -10.0f);
    }
    CASE_END();
    /* integral anti-windup clamp */
    CASE_BEGIN();
    {
        pid_ctrl_t p; setup(&p, 0.0f, 1.0f, 0.0f, -100.0f, 100.0f, -2.0f, 2.0f);
        pid_init(&p);
        float u = 0;
        for (int i = 0; i < 100; i++) u = pid_step(&p, 10.0f, 0.0f, 0.1f);
        CHECK(h_close(u, 2.0, 1e-5, 1e-5));
        u = pid_step(&p, -1.0f, 0.0f, 0.1f); /* integral 2.0 - 0.1 = 1.9 */
        CHECK(h_close(u, 1.9, 1e-4, 1e-4));
    }
    CASE_END();
    /* derivative term: second call, constant setpoint, measurement moves */
    CASE_BEGIN();
    {
        pid_ctrl_t p; setup(&p, 0.0f, 0.0f, 1.0f, -1000.0f, 1000.0f, -1.0f, 1.0f);
        pid_ctrl_t g = p; ref_state s = {0, 0, 1};
        pid_init(&p);
        CHECK(h_close(pid_step(&p, 1.0f, 0.0f, 0.1f), ref_step(&g, &s, 1.0f, 0.0f, 0.1f), 1e-5, 1e-5));
        CHECK(h_close(pid_step(&p, 2.0f, 0.5f, 0.1f), ref_step(&g, &s, 2.0f, 0.5f, 0.1f), 1e-4, 1e-4));
    }
    CASE_END();
    for (int k = 0; k < 12; k++) { CASE_BEGIN(); run_closed_loop(300); CASE_END(); }
}
