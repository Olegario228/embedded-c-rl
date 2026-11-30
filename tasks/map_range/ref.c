int32_t map_range(int32_t x, int32_t in_min, int32_t in_max, int32_t out_min, int32_t out_max) {
    int64_t xv = x;
#if P_CLAMP
    int32_t lo = in_min < in_max ? in_min : in_max;
    int32_t hi = in_min < in_max ? in_max : in_min;
    if (xv < lo) xv = lo;
    if (xv > hi) xv = hi;
#endif
    return (int32_t)((xv - in_min) * ((int64_t)out_max - out_min) / ((int64_t)in_max - in_min) + out_min);
}
