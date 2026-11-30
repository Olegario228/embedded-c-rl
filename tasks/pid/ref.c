void pid_init(pid_ctrl_t *p) {
    p->integral = 0.0f;
    p->prev = 0.0f;
    p->first = 1;
}

float pid_step(pid_ctrl_t *p, float setpoint, float measurement, float dt) {
    float err = setpoint - measurement;
    p->integral += err * dt;
    if (p->integral > p->i_max) p->integral = p->i_max;
    if (p->integral < p->i_min) p->integral = p->i_min;
    float deriv = 0.0f;
    if (!p->first) {
#if P_DOM
        deriv = -(measurement - p->prev) / dt;
#else
        deriv = (err - p->prev) / dt;
#endif
    }
#if P_DOM
    p->prev = measurement;
#else
    p->prev = err;
#endif
    p->first = 0;
    float out = p->kp * err + p->ki * p->integral + p->kd * deriv;
    if (out > p->out_max) out = p->out_max;
    if (out < p->out_min) out = p->out_min;
    return out;
}
