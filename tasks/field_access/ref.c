static uint64_t ref_mask(unsigned width) { return (width >= 64u) ? ~0ULL : ((1ULL << width) - 1u); }

P_T field_read(P_T reg, unsigned shift, unsigned width) {
    return (P_T)(((uint64_t)reg >> shift) & ref_mask(width));
}

P_T field_write(P_T reg, unsigned shift, unsigned width, P_T value) {
    uint64_t m = ref_mask(width) << shift;
    return (P_T)(((uint64_t)reg & ~m) | (((uint64_t)value << shift) & m));
}
