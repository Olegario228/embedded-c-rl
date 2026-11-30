P_T reverse_bits(P_T x) {
    P_T r = 0;
    for (int i = 0; i < P_BITS; i++) {
        r = (P_T)((r << 1) | (x & 1u));
        x = (P_T)(x >> 1);
    }
    return r;
}

unsigned count_ones(P_T x) {
    unsigned c = 0;
    while (x) { x = (P_T)(x & (x - 1u)); c++; }
    return c;
}
