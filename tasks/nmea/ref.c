static int hexval(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

bool nmea_checksum_ok(const char *s) {
    if (s == NULL || s[0] != '$') return false;
    unsigned char ck = 0;
    const char *p = s + 1;
    while (*p && *p != '*') {
        if (*p == '$') return false;
        ck ^= (unsigned char)*p;
        p++;
    }
    if (*p != '*') return false;
    int h = hexval(p[1]);
    if (h < 0) return false;
    int l = hexval(p[2]);
    if (l < 0) return false;
    p += 3;
    if (!(p[0] == '\0' || (p[0] == '\r' && p[1] == '\n' && p[2] == '\0'))) return false;
    return ((h << 4) | l) == ck;
}
