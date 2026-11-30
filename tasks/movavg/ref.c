void ma_init(movavg_t *m) {
    for (uint32_t i = 0; i < MA_WINDOW; i++) m->samples[i] = 0;
    m->index = 0;
    m->filled = 0;
    m->sum = 0;
}

int32_t ma_update(movavg_t *m, int32_t x) {
    if (m->filled == MA_WINDOW) m->sum -= m->samples[m->index];
    else m->filled++;
    m->samples[m->index] = x;
    m->sum += x;
    m->index = (m->index + 1u) % MA_WINDOW;
    return (int32_t)(m->sum / (int64_t)m->filled);
}
