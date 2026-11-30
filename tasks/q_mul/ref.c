int16_t q_mul(int16_t a, int16_t b) {
    int32_t p = (int32_t)a * (int32_t)b;
#if P_ROUND
    p += (int32_t)1 << (P_FRAC - 1);
#endif
    p >>= P_FRAC; /* gcc: arithmetic shift for signed values */
    if (p > INT16_MAX) return INT16_MAX;
    if (p < INT16_MIN) return INT16_MIN;
    return (int16_t)p;
}
