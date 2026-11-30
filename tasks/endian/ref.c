#define R_NB (P_BITS / 8)

P_T load_u(const uint8_t *p) {
    P_T v = 0;
    for (int i = 0; i < R_NB; i++) {
        int sh = P_BIG ? 8 * (R_NB - 1 - i) : 8 * i;
        v |= (P_T)((P_T)p[i] << sh);
    }
    return v;
}

void store_u(uint8_t *p, P_T v) {
    for (int i = 0; i < R_NB; i++) {
        int sh = P_BIG ? 8 * (R_NB - 1 - i) : 8 * i;
        p[i] = (uint8_t)(v >> sh);
    }
}
