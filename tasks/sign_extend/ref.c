int32_t sign_extend(uint32_t x, unsigned bits) {
    if (bits >= 32u) return (int32_t)x;
    uint32_t m = 1u << (bits - 1u);
    x &= (1u << bits) - 1u;
    return (int32_t)(x ^ m) - (int32_t)m;
}
