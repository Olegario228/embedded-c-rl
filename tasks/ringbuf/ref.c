void rb_init(ringbuf_t *rb) { rb->head = 0; rb->tail = 0; rb->count = 0; }

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    if (rb->count == RB_CAPACITY) {
#if P_OVERWRITE
        rb->buf[rb->head] = byte;
        rb->head = (uint16_t)((rb->head + 1u) % RB_CAPACITY);
        rb->tail = rb->head;
#endif
        return false;
    }
    rb->buf[rb->head] = byte;
    rb->head = (uint16_t)((rb->head + 1u) % RB_CAPACITY);
    rb->count++;
    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    if (rb->count == 0) return false;
    *out = rb->buf[rb->tail];
    rb->tail = (uint16_t)((rb->tail + 1u) % RB_CAPACITY);
    rb->count--;
    return true;
}

uint16_t rb_count(const ringbuf_t *rb) { return rb->count; }
