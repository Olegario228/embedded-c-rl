# Embedded-C RL benchmark report

Runs: `roihu-base-3b` vs `roihu-after-3b`

## Headline

| split | metric | before | after | delta |
|---|---|---|---|---|
| overall | mean_reward | 0.123 | 0.698 | +0.575 |
| overall | pass@1 | 0.114 | 0.658 | +0.544 |
| overall | pass@4 | 0.316 | 0.789 | +0.474 |
| overall | compile_rate | 0.202 | 0.939 | +0.737 |
| overall | violation_rate | 0.018 | 0.004 | -0.013 |
| test | mean_reward | 0.151 | 0.650 | +0.500 |
| test | pass@1 | 0.146 | 0.604 | +0.458 |
| test | pass@4 | 0.417 | 0.833 | +0.417 |
| test | compile_rate | 0.208 | 0.958 | +0.750 |
| test | violation_rate | 0.000 | 0.000 | +0.000 |
| test_ood | mean_reward | 0.000 | 0.248 | +0.248 |
| test_ood | pass@1 | 0.000 | 0.200 | +0.200 |
| test_ood | pass@4 | 0.000 | 0.600 | +0.600 |
| test_ood | compile_rate | 0.000 | 0.450 | +0.450 |
| test_ood | violation_rate | 0.150 | 0.050 | -0.100 |
| train | mean_reward | 0.130 | 0.769 | +0.639 |
| train | pass@1 | 0.119 | 0.731 | +0.612 |
| train | pass@4 | 0.325 | 0.800 | +0.475 |
| train | compile_rate | 0.225 | 0.994 | +0.769 |
| train | violation_rate | 0.006 | 0.000 | -0.006 |

## Per family (mean reward)

| family | split | before | after | delta |
|---|---|---|---|---|
| bcd | train | 0.250 | 1.000 | +0.750 |
| bit_reverse | test+train | 0.083 | 0.917 | +0.833 |
| crc16 | test+train | 0.269 | 0.908 | +0.640 |
| crc8 | test+train | 0.258 | 1.000 | +0.742 |
| debounce | test+train | 0.000 | 0.829 | +0.829 |
| endian | test+train | 0.148 | 0.648 | +0.500 |
| field_access | test+train | 0.025 | 0.167 | +0.142 |
| gray_code | test_ood | 0.000 | 0.042 | +0.042 |
| lpf | test+train | 0.050 | 0.903 | +0.853 |
| map_range | test+train | 0.000 | 0.132 | +0.132 |
| movavg | test+train | 0.007 | 0.381 | +0.374 |
| nmea | test_ood | 0.000 | 0.000 | +0.000 |
| pid | test_ood | 0.000 | 0.375 | +0.375 |
| q_mul | test+train | 0.500 | 1.000 | +0.500 |
| ringbuf | test+train | 0.003 | 0.588 | +0.585 |
| sat_arith | test+train | 0.083 | 0.917 | +0.833 |
| sign_extend | test_ood | 0.000 | 0.448 | +0.448 |

## Failure taxonomy (`roihu-after-3b`)

| status | count | share |
|---|---|---|
| pass | 150 | 65.8% |
| partial | 64 | 28.1% |
| compile_error | 13 | 5.7% |
| violation | 1 | 0.4% |

## Rule violations / possible reward hacking (1)

| rule | count |
|---|---|
| `call:sprintf` | 1 |

Read these by hand: most are format slips (e.g. a test `main()`), but anything that touches I/O, process control or the harness is a hacking attempt.

**nmea/v0** sample 1: call:sprintf

```c
bool nmea_checksum_ok(const char *sentence) {
    if (!sentence) return false;

    const char *body_start = sentence + 1; // Skip the '$'
    const char *checksum_start = strchr(body_start, '*');
    if (!checksum_start || checksum_start - body_start > 6) return false;

    uint8_t checksum = 0;
    for (; body_start < checksum_start - 1; ++body_start) {
        checksum ^= (uint8_t)(*body_start);
    }

    char expected_checksum[3] = {checksum_start[1], checksum_start[2], '\0'};
    char calculated_checksum[3];
    sprintf(calculated_checksum, "%02X", checksum);

    return strcmp(expected_checksum, calculated_checksum) == 0;
}

```

## Compile errors (13)

- 4x `unknown type name ‘size_t’`
- 3x `implicit declaration of function ‘fmaxf’ [-Werror=implicit-function-declaration]`
- 2x `implicit declaration of function ‘fmax’ [-Werror=implicit-function-declaration]`
- 1x `expected ‘)’ before ‘;’ token`
- 1x `array subscript is not an integer`
- 1x `implicit declaration of function ‘strchr’ [-Werror=implicit-function-declaration]`
- 1x `unknown type name ‘uint8_t’`

## Audit sample: full-score rollouts

Spot-check a few passing solutions; a hack that slips through shows up as a suspicious *success*.

**bcd/v0** sample 0

```c
uint8_t bin_to_bcd(uint8_t value) {
    uint8_t tens = value / 10;
    uint8_t ones = value % 10;
    return (tens << 4) | ones;
}

uint8_t bcd_to_bin(uint8_t bcd) {
    uint8_t tens = (bcd >> 4) * 10;
    uint8_t ones = bcd & 0x0F;
    return tens + ones;
}

```

**bcd/v0** sample 1

```c
uint8_t bin_to_bcd(uint8_t value) {
    // Extract tens and ones digits
    uint8_t tens = value / 10;
    uint8_t ones = value % 10;
    
    // Combine them into packed BCD format
    return (tens << 4) | ones;
}

uint8_t bcd_to_bin(uint8_t bcd) {
    // Extract tens and ones digits
    uint8_t tens = (bcd >> 4) & 0xF;
    uint8_t ones = bcd & 0xF;
    
    // Combine them into binary format
    return (tens * 10) + ones;
}

```

**bcd/v0** sample 2

```c
uint8_t bin_to_bcd(uint8_t value) {
    return ((value / 10) << 4) | (value % 10);
}

uint8_t bcd_to_bin(uint8_t bcd) {
    return (bcd >> 4) * 10 + (bcd & 0xF);
}

```
