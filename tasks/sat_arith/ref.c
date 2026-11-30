#define R_MAX ((int64_t)((1ULL << (P_BITS - 1)) - 1))
#define R_MIN (-R_MAX - 1)

static P_T clamp64(int64_t v) {
    if (v > R_MAX) return (P_T)R_MAX;
    if (v < R_MIN) return (P_T)R_MIN;
    return (P_T)v;
}

P_T sat_add(P_T a, P_T b) { return clamp64((int64_t)a + (int64_t)b); }
P_T sat_sub(P_T a, P_T b) { return clamp64((int64_t)a - (int64_t)b); }
