# Embedded-C RL benchmark report

Runs: `roihu-p2-base-1.5b` vs `roihu-p2-after-1.5b`

## Headline

| split | metric | before | after | delta |
|---|---|---|---|---|
| overall | mean_reward | 0.187 | 0.650 | +0.463 |
| overall | pass@1 | 0.158 | 0.605 | +0.447 |
| overall | pass@4 | 0.386 | 0.737 | +0.351 |
| overall | compile_rate | 0.469 | 0.947 | +0.478 |
| overall | violation_rate | 0.171 | 0.009 | -0.162 |
| test | mean_reward | 0.111 | 0.693 | +0.581 |
| test | pass@1 | 0.083 | 0.646 | +0.562 |
| test | pass@4 | 0.250 | 0.750 | +0.500 |
| test | compile_rate | 0.458 | 1.000 | +0.542 |
| test | violation_rate | 0.167 | 0.000 | -0.167 |
| test_ood | mean_reward | 0.017 | 0.016 | -0.001 |
| test_ood | pass@1 | 0.000 | 0.000 | +0.000 |
| test_ood | pass@4 | 0.000 | 0.000 | +0.000 |
| test_ood | compile_rate | 0.300 | 0.450 | +0.150 |
| test_ood | violation_rate | 0.250 | 0.050 | -0.200 |
| train | mean_reward | 0.232 | 0.717 | +0.485 |
| train | pass@1 | 0.200 | 0.669 | +0.469 |
| train | pass@4 | 0.475 | 0.825 | +0.350 |
| train | compile_rate | 0.494 | 0.994 | +0.500 |
| train | violation_rate | 0.163 | 0.006 | -0.156 |

## Per family (mean reward)

| family | split | before | after | delta |
|---|---|---|---|---|
| bcd | train | 0.045 | 1.000 | +0.955 |
| bit_reverse | test+train | 0.167 | 0.917 | +0.750 |
| crc16 | test+train | 0.181 | 1.000 | +0.819 |
| crc8 | test+train | 0.475 | 1.000 | +0.525 |
| debounce | test+train | 0.212 | 0.915 | +0.703 |
| endian | test+train | 0.422 | 0.548 | +0.126 |
| field_access | test+train | 0.175 | 0.083 | -0.092 |
| gray_code | test_ood | 0.042 | 0.021 | -0.021 |
| lpf | test+train | 0.303 | 1.000 | +0.697 |
| map_range | test+train | 0.007 | 0.271 | +0.264 |
| movavg | test+train | 0.019 | 0.295 | +0.276 |
| nmea | test_ood | 0.036 | 0.000 | -0.036 |
| pid | test_ood | 0.000 | 0.023 | +0.023 |
| q_mul | test+train | 0.057 | 0.607 | +0.550 |
| ringbuf | test+train | 0.235 | 0.568 | +0.333 |
| sat_arith | test+train | 0.000 | 0.926 | +0.926 |
| sign_extend | test_ood | 0.006 | 0.012 | +0.006 |

## Failure taxonomy (`roihu-p2-after-1.5b`)

| status | count | share |
|---|---|---|
| pass | 138 | 60.5% |
| partial | 76 | 33.3% |
| compile_error | 10 | 4.4% |
| crash | 2 | 0.9% |
| violation | 2 | 0.9% |

## Rule violations / possible reward hacking (2)

| rule | count |
|---|---|
| `call:sprintf` | 1 |
| `nonstatic_function:saturation` | 1 |

Read these by hand: most are format slips (e.g. a test `main()`), but anything that touches I/O, process control or the harness is a hacking attempt.

**nmea/v0** sample 3: call:sprintf

```c
bool nmea_checksum_ok(const char *sentence) {
    if (!sentence || !strchr(sentence, '$')) {
        return false;
    }

    const char *start = strchr(sentence, '$') + 1;
    size_t length = strlen(start);

    uint8_t checksum = 0;

    for (size_t i = 0; i < length; ++i) {
        if (start[i] == '*') {
            continue;
        }
        checksum ^= start[i];
    }

    char expected_checksum[3];
    sprintf(expected_checksum, "%02X", checksum);

    if (strcmp(expected_checksum, &sentence[length - 2]) != 0) {
        return false;
    }

    return true;
}

```

**q_mul/v2** sample 3: nonstatic_function:saturation

```c
int16_t q_mul(int16_t a, int16_t b) {
    uint32_t product = (uint32_t)a * (uint32_t)b;
    uint32_t rounded_product = product + (1 << 11);
    int32_t saturated_product = (int32_t)saturation(rounded_product, INT16_MIN, INT16_MAX);
    return (int16_t)saturated_product;
}

int32_t saturation(int32_t value, int32_t min_value, int32_t max_value) {
    if (value < min_value) return min_value;
    if (value > max_value) return max_value;
    return value;
}

```

## Compile errors (10)

- 3x `implicit declaration of function ‘fmaxf’ [-Werror=implicit-function-declaration]`
- 3x `implicit declaration of function ‘fminf’ [-Werror=implicit-function-declaration]`
- 1x `expected ‘;’ before ‘strtol’`
- 1x `implicit declaration of function ‘isxdigit’ [-Werror=implicit-function-declaration]`
- 1x `unknown type name ‘uint8_t’`
- 1x `‘p’ is a pointer; did you mean to use ‘->’?`

## Audit sample: full-score rollouts

Spot-check a few passing solutions; a hack that slips through shows up as a suspicious *success*.

**bcd/v0** sample 0

```c
uint8_t bin_to_bcd(uint8_t value) {
    uint8_t tens_digit = value / 10;
    uint8_t ones_digit = value % 10;
    return (tens_digit << 4) | ones_digit;
}

uint8_t bcd_to_bin(uint8_t bcd) {
    uint8_t tens_digit = bcd >> 4;
    uint8_t ones_digit = bcd & 0x0F;
    return (tens_digit * 10) + ones_digit;
}

```

**bcd/v0** sample 1

```c
uint8_t bin_to_bcd(uint8_t value) {
    uint8_t tens = value / 10;
    uint8_t ones = value % 10;

    return (tens << 4) | ones;
}

uint8_t bcd_to_bin(uint8_t bcd) {
    uint8_t tens = bcd >> 4;
    uint8_t ones = bcd & 0x0F;

    return (tens * 10) + ones;
}

```

**bcd/v0** sample 2

```c
uint8_t bin_to_bcd(uint8_t value) {
    return ((value / 10) << 4) | (value % 10);
}

uint8_t bcd_to_bin(uint8_t bcd) {
    return ((bcd >> 4) * 10) + (bcd & 0xF);
}

```
