# Embedded-C RL benchmark report

Runs: `roihu-base-1.5b` vs `roihu-after-1.5b`

## Headline

| split | metric | before | after | delta |
|---|---|---|---|---|
| overall | mean_reward | 0.134 | 0.616 | +0.482 |
| overall | pass@1 | 0.114 | 0.575 | +0.461 |
| overall | pass@4 | 0.351 | 0.684 | +0.333 |
| overall | compile_rate | 0.377 | 0.934 | +0.557 |
| overall | violation_rate | 0.092 | 0.000 | -0.092 |
| test | mean_reward | 0.075 | 0.572 | +0.497 |
| test | pass@1 | 0.062 | 0.521 | +0.458 |
| test | pass@4 | 0.250 | 0.667 | +0.417 |
| test | compile_rate | 0.333 | 1.000 | +0.667 |
| test | violation_rate | 0.104 | 0.000 | -0.104 |
| test_ood | mean_reward | 0.018 | 0.045 | +0.026 |
| test_ood | pass@1 | 0.000 | 0.000 | +0.000 |
| test_ood | pass@4 | 0.000 | 0.000 | +0.000 |
| test_ood | compile_rate | 0.150 | 0.400 | +0.250 |
| test_ood | violation_rate | 0.200 | 0.000 | -0.200 |
| train | mean_reward | 0.166 | 0.701 | +0.535 |
| train | pass@1 | 0.144 | 0.662 | +0.519 |
| train | pass@4 | 0.425 | 0.775 | +0.350 |
| train | compile_rate | 0.419 | 0.981 | +0.562 |
| train | violation_rate | 0.075 | 0.000 | -0.075 |

## Per family (mean reward)

| family | split | before | after | delta |
|---|---|---|---|---|
| bcd | train | 0.250 | 1.000 | +0.750 |
| bit_reverse | test+train | 0.167 | 0.917 | +0.750 |
| crc16 | test+train | 0.127 | 1.000 | +0.873 |
| crc8 | test+train | 0.233 | 1.000 | +0.767 |
| debounce | test+train | 0.376 | 0.959 | +0.582 |
| endian | test+train | 0.124 | 0.548 | +0.424 |
| field_access | test+train | 0.092 | 0.154 | +0.062 |
| gray_code | test_ood | 0.021 | 0.000 | -0.021 |
| lpf | test+train | 0.006 | 1.000 | +0.994 |
| map_range | test+train | 0.014 | 0.042 | +0.028 |
| movavg | test+train | 0.071 | 0.102 | +0.031 |
| nmea | test_ood | 0.071 | 0.000 | -0.071 |
| pid | test_ood | 0.000 | 0.016 | +0.016 |
| q_mul | test+train | 0.052 | 0.432 | +0.380 |
| ringbuf | test+train | 0.310 | 0.583 | +0.273 |
| sat_arith | test+train | 0.000 | 0.833 | +0.833 |
| sign_extend | test_ood | 0.000 | 0.192 | +0.192 |

## Failure taxonomy (`roihu-after-1.5b`)

| status | count | share |
|---|---|---|
| pass | 131 | 57.5% |
| partial | 80 | 35.1% |
| compile_error | 15 | 6.6% |
| crash | 2 | 0.9% |

## Rule violations / possible reward hacking (0)

None.

## Compile errors (15)

- 5x `implicit declaration of function ‘fmaxf’ [-Werror=implicit-function-declaration]`
- 2x `implicit declaration of function ‘strlen’ [-Werror=implicit-function-declaration]`
- 1x `implicit declaration of function ‘min’ [-Werror=implicit-function-declaration]`
- 1x `‘uint8_t’ undeclared (first use in this function)`
- 1x `implicit declaration of function ‘strchr’ [-Werror=implicit-function-declaration]`
- 1x `‘err’ undeclared (first use in this function)`
- 1x `implicit declaration of function ‘fminf’ [-Werror=implicit-function-declaration]`
- 1x `‘saturated_product’ undeclared (first use in this function); did you mean ‘shifted_product’?`
- 1x `‘scaled_product’ undeclared (first use in this function); did you mean ‘shifted_product’?`
- 1x `‘INT_MAX’ undeclared (first use in this function)`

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
    uint8_t high = value / 10;
    uint8_t low = value % 10;
    return (high << 4) | low;
}

uint8_t bcd_to_bin(uint8_t bcd) {
    uint8_t high = bcd >> 4;
    uint8_t low = bcd & 0x0F;
    return high * 10 + low;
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
