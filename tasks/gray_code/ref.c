uint32_t to_gray(uint32_t x) { return x ^ (x >> 1); }

uint32_t from_gray(uint32_t g) {
    g ^= g >> 16;
    g ^= g >> 8;
    g ^= g >> 4;
    g ^= g >> 2;
    g ^= g >> 1;
    return g;
}
