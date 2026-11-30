void debounce_init(debounce_t *d, bool initial_state) {
    d->state = initial_state;
    d->count = 0;
}

bool debounce_update(debounce_t *d, bool raw_sample) {
    if (raw_sample != d->state) {
        if (++d->count >= P_N) {
            d->state = raw_sample;
            d->count = 0;
        }
    } else {
        d->count = 0;
    }
    return d->state;
}
