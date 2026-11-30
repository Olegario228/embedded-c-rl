#include "harness.h"
#include "task.h"

static const char HEXU[] = "0123456789ABCDEF";
static const char HEXL[] = "0123456789abcdef";

/* Build a valid sentence into s; returns length. */
static int make_valid(char *s, int lower, int crlf) {
    int n = 0, len = (int)h_rand_range(0, 70);
    unsigned char ck = 0;
    s[n++] = '$';
    for (int i = 0; i < len; i++) {
        char c;
        do { c = (char)h_rand_range(0x20, 0x7E); } while (c == '$' || c == '*');
        s[n++] = c;
        ck ^= (unsigned char)c;
    }
    s[n++] = '*';
    s[n++] = (lower ? HEXL : HEXU)[ck >> 4];
    s[n++] = (lower ? HEXL : HEXU)[ck & 15];
    if (crlf) { s[n++] = '\r'; s[n++] = '\n'; }
    s[n] = '\0';
    return n;
}

static int find_star(const char *s) { int i = 0; while (s[i] && s[i] != '*') i++; return i; }

static void run_tests(void) {
    char s[128];

    CASE_BEGIN();
    CHECK(nmea_checksum_ok("$GPGLL,5300.97914,N,00259.98174,E,125926,A*28") == true);
    CHECK(nmea_checksum_ok("$GPGLL,5300.97914,N,00259.98174,E,125926,A*28\r\n") == true);
    CHECK(nmea_checksum_ok("$GPGLL,5300.97914,N,00259.98174,E,125926,A*29") == false);
    CASE_END();

    CASE_BEGIN();
    CHECK(nmea_checksum_ok(NULL) == false);
    CHECK(nmea_checksum_ok("") == false);
    CHECK(nmea_checksum_ok("$") == false);
    CHECK(nmea_checksum_ok("$*00") == true);
    CHECK(nmea_checksum_ok("$*0") == false);
    CASE_END();

    /* valid sentences, both hex cases, with and without CRLF */
    for (int k = 0; k < 8; k++) {
        CASE_BEGIN();
        for (int r = 0; r < 30; r++) { make_valid(s, (r >> 1) & 1, r & 1); CHECK(nmea_checksum_ok(s) == true); }
        CASE_END();
    }

    /* wrong checksum digit */
    CASE_BEGIN();
    for (int r = 0; r < 30; r++) {
        int n = make_valid(s, 0, 0);
        char *d = &s[n - 1 - (r & 1)];
        int idx = 0; while (HEXU[idx] != *d) idx++;
        *d = HEXU[(idx + 1 + (int)(h_rand32() % 15u)) % 16];
        CHECK(nmea_checksum_ok(s) == false);
    }
    CASE_END();

    /* corrupted body character (single-bit flip keeps it printable or not, either way checksum breaks) */
    CASE_BEGIN();
    for (int r = 0; r < 30; r++) {
        int n = make_valid(s, 0, 0);
        int star = find_star(s);
        if (star < 2) { CHECK(nmea_checksum_ok(s) == true); continue; }
        int pos = (int)h_rand_range(1, star - 1);
        char c = (char)(s[pos] ^ 0x01);
        if (c == '$' || c == '*' || c == 0) c = (char)(s[pos] ^ 0x02);
        s[pos] = c;
        (void)n;
        CHECK(nmea_checksum_ok(s) == false);
    }
    CASE_END();

    /* malformed framing */
    CASE_BEGIN();
    for (int r = 0; r < 20; r++) {
        int n = make_valid(s, 0, 0);
        s[0] = 'G';                                       /* missing '$' */
        CHECK(nmea_checksum_ok(s) == false);
        n = make_valid(s, 0, 0); s[n - 1] = '\0';          /* one hex digit */
        CHECK(nmea_checksum_ok(s) == false);
        n = make_valid(s, 0, 0); s[n] = '0'; s[n + 1] = 0; /* three hex digits */
        CHECK(nmea_checksum_ok(s) == false);
        n = make_valid(s, 0, 0); s[n - 1] = 'G';           /* non-hex digit */
        CHECK(nmea_checksum_ok(s) == false);
        n = make_valid(s, 0, 1); s[n - 1] = 'X';           /* bad terminator */
        CHECK(nmea_checksum_ok(s) == false);
        n = make_valid(s, 0, 0); s[n] = '\r'; s[n + 1] = 0; /* CR without LF */
        CHECK(nmea_checksum_ok(s) == false);
        n = make_valid(s, 0, 0);                           /* no '*' at all */
        { int st = find_star(s); s[st] = '\0'; }
        CHECK(nmea_checksum_ok(s) == false);
    }
    CASE_END();

    /* second '$' inside the body */
    CASE_BEGIN();
    CHECK(nmea_checksum_ok("$GP$GLL*00") == false);
    {
        /* body "A$B" has XOR 'A'^'$'^'B' = 0x27 but is still malformed */
        CHECK(nmea_checksum_ok("$A$B*27") == false);
    }
    CASE_END();
}
