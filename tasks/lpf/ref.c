void lpf_init(lpf_t *f, int32_t initial) { f->y = initial; }

int32_t lpf_update(lpf_t *f, int32_t x) {
    int32_t d = x - f->y;
    int32_t q = d / (1 << P_K);
    if ((d % (1 << P_K) != 0) && d < 0) q -= 1; /* floor, portable */
    f->y += q;
    return f->y;
}
