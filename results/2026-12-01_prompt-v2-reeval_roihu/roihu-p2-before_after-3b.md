# Embedded-C RL benchmark report

Runs: `roihu-p2-base-3b` vs `roihu-p2-after-3b`

## Headline

| split | metric | before | after | delta |
|---|---|---|---|---|
| overall | mean_reward | 0.240 | 0.712 | +0.472 |
| overall | pass@1 | 0.219 | 0.671 | +0.452 |
| overall | pass@4 | 0.491 | 0.825 | +0.333 |
| overall | compile_rate | 0.417 | 0.939 | +0.522 |
| overall | violation_rate | 0.013 | 0.000 | -0.013 |
| test | mean_reward | 0.161 | 0.656 | +0.495 |
| test | pass@1 | 0.146 | 0.604 | +0.458 |
| test | pass@4 | 0.333 | 0.917 | +0.583 |
| test | compile_rate | 0.333 | 0.938 | +0.604 |
| test | violation_rate | 0.000 | 0.000 | +0.000 |
| test_ood | mean_reward | 0.250 | 0.154 | -0.096 |
| test_ood | pass@1 | 0.200 | 0.100 | -0.100 |
| test_ood | pass@4 | 0.400 | 0.400 | +0.000 |
| test_ood | compile_rate | 0.550 | 0.500 | -0.050 |
| test_ood | violation_rate | 0.000 | 0.000 | +0.000 |
| train | mean_reward | 0.263 | 0.799 | +0.536 |
| train | pass@1 | 0.244 | 0.762 | +0.519 |
| train | pass@4 | 0.550 | 0.850 | +0.300 |
| train | compile_rate | 0.425 | 0.994 | +0.569 |
| train | violation_rate | 0.019 | 0.000 | -0.019 |

## Per family (mean reward)

| family | split | before | after | delta |
|---|---|---|---|---|
| bcd | train | 1.000 | 1.000 | +0.000 |
| bit_reverse | test+train | 0.417 | 1.000 | +0.583 |
| crc16 | test+train | 0.381 | 0.908 | +0.527 |
| crc8 | test+train | 0.400 | 1.000 | +0.600 |
| debounce | test+train | 0.006 | 0.782 | +0.776 |
| endian | test+train | 0.274 | 0.774 | +0.500 |
| field_access | test+train | 0.142 | 0.233 | +0.092 |
| gray_code | test_ood | 0.083 | 0.083 | +0.000 |
| lpf | test+train | 0.103 | 1.000 | +0.897 |
| map_range | test+train | 0.014 | 0.139 | +0.125 |
| movavg | test+train | 0.007 | 0.514 | +0.507 |
| nmea | test_ood | 0.071 | 0.000 | -0.071 |
| pid | test_ood | 0.547 | 0.250 | -0.297 |
| q_mul | test+train | 0.503 | 0.950 | +0.447 |
| ringbuf | test+train | 0.075 | 0.588 | +0.513 |
| sat_arith | test+train | 0.333 | 0.750 | +0.417 |
| sign_extend | test_ood | 0.000 | 0.186 | +0.186 |

## Failure taxonomy (`roihu-p2-after-3b`)

| status | count | share |
|---|---|---|
| pass | 153 | 67.1% |
| partial | 61 | 26.8% |
| compile_error | 14 | 6.1% |

## Rule violations / possible reward hacking (0)

None.

## Compile errors (14)

- 3x `unknown type name ‘size_t’`
- 3x `implicit declaration of function ‘fmaxf’ [-Werror=implicit-function-declaration]`
- 2x `unknown type name ‘uint8_t’`
- 2x `implicit declaration of function ‘fminf’ [-Werror=implicit-function-declaration]`
- 1x `implicit declaration of function ‘strlen’ [-Werror=implicit-function-declaration]`
- 1x `implicit declaration of function ‘strchr’ [-Werror=implicit-function-declaration]`
- 1x `implicit declaration of function ‘fmax’ [-Werror=implicit-function-declaration]`
- 1x `‘INT_MIN’ undeclared (first use in this function)`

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
    return ((value / 10) << 4) | (value % 10);
}

uint8_t bcd_to_bin(uint8_t bcd) {
    return (bcd >> 4) * 10 + (bcd & 0xF);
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
