# Embedded-C RL benchmark report

Runs: `roihu-after-3b` vs `roihu-p2-after-3b`

## Headline

| split | metric | before | after | delta |
|---|---|---|---|---|
| overall | mean_reward | 0.698 | 0.712 | +0.014 |
| overall | pass@1 | 0.658 | 0.671 | +0.013 |
| overall | pass@4 | 0.789 | 0.825 | +0.035 |
| overall | compile_rate | 0.939 | 0.939 | +0.000 |
| overall | violation_rate | 0.004 | 0.000 | -0.004 |
| test | mean_reward | 0.650 | 0.656 | +0.005 |
| test | pass@1 | 0.604 | 0.604 | +0.000 |
| test | pass@4 | 0.833 | 0.917 | +0.083 |
| test | compile_rate | 0.958 | 0.938 | -0.021 |
| test | violation_rate | 0.000 | 0.000 | +0.000 |
| test_ood | mean_reward | 0.248 | 0.154 | -0.094 |
| test_ood | pass@1 | 0.200 | 0.100 | -0.100 |
| test_ood | pass@4 | 0.600 | 0.400 | -0.200 |
| test_ood | compile_rate | 0.450 | 0.500 | +0.050 |
| test_ood | violation_rate | 0.050 | 0.000 | -0.050 |
| train | mean_reward | 0.769 | 0.799 | +0.030 |
| train | pass@1 | 0.731 | 0.762 | +0.031 |
| train | pass@4 | 0.800 | 0.850 | +0.050 |
| train | compile_rate | 0.994 | 0.994 | +0.000 |
| train | violation_rate | 0.000 | 0.000 | +0.000 |

## Per family (mean reward)

| family | split | before | after | delta |
|---|---|---|---|---|
| bcd | train | 1.000 | 1.000 | +0.000 |
| bit_reverse | test+train | 0.917 | 1.000 | +0.083 |
| crc16 | test+train | 0.908 | 0.908 | +0.000 |
| crc8 | test+train | 1.000 | 1.000 | +0.000 |
| debounce | test+train | 0.829 | 0.782 | -0.047 |
| endian | test+train | 0.648 | 0.774 | +0.126 |
| field_access | test+train | 0.167 | 0.233 | +0.067 |
| gray_code | test_ood | 0.042 | 0.083 | +0.042 |
| lpf | test+train | 0.903 | 1.000 | +0.097 |
| map_range | test+train | 0.132 | 0.139 | +0.007 |
| movavg | test+train | 0.381 | 0.514 | +0.133 |
| nmea | test_ood | 0.000 | 0.000 | +0.000 |
| pid | test_ood | 0.375 | 0.250 | -0.125 |
| q_mul | test+train | 1.000 | 0.950 | -0.050 |
| ringbuf | test+train | 0.588 | 0.588 | +0.000 |
| sat_arith | test+train | 0.917 | 0.750 | -0.167 |
| sign_extend | test_ood | 0.448 | 0.186 | -0.262 |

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
