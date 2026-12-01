# Embedded-C RL benchmark report

Runs: `roihu-base-1.5b-p2` vs `roihu-after-1.5b-p2`

## Headline

| split | metric | before | after | delta |
|---|---|---|---|---|
| overall | mean_reward | 0.167 | 0.631 | +0.464 |
| overall | pass@1 | 0.136 | 0.583 | +0.447 |
| overall | pass@4 | 0.386 | 0.684 | +0.298 |
| overall | compile_rate | 0.491 | 0.921 | +0.430 |
| overall | violation_rate | 0.154 | 0.000 | -0.154 |
| test | mean_reward | 0.181 | 0.605 | +0.425 |
| test | pass@1 | 0.146 | 0.521 | +0.375 |
| test | pass@4 | 0.333 | 0.583 | +0.250 |
| test | compile_rate | 0.583 | 0.979 | +0.396 |
| test | violation_rate | 0.104 | 0.000 | -0.104 |
| test_ood | mean_reward | 0.000 | 0.006 | +0.006 |
| test_ood | pass@1 | 0.000 | 0.000 | +0.000 |
| test_ood | pass@4 | 0.000 | 0.000 | +0.000 |
| test_ood | compile_rate | 0.150 | 0.400 | +0.250 |
| test_ood | violation_rate | 0.350 | 0.000 | -0.350 |
| train | mean_reward | 0.184 | 0.717 | +0.533 |
| train | pass@1 | 0.150 | 0.675 | +0.525 |
| train | pass@4 | 0.450 | 0.800 | +0.350 |
| train | compile_rate | 0.506 | 0.969 | +0.463 |
| train | violation_rate | 0.144 | 0.000 | -0.144 |

## Per family (mean reward)

| family | split | before | after | delta |
|---|---|---|---|---|
| bcd | train | 0.273 | 1.000 | +0.727 |
| bit_reverse | test+train | 0.089 | 1.000 | +0.911 |
| crc16 | test+train | 0.098 | 1.000 | +0.902 |
| crc8 | test+train | 0.569 | 1.000 | +0.431 |
| debounce | test+train | 0.226 | 0.956 | +0.729 |
| endian | test+train | 0.246 | 0.546 | +0.300 |
| field_access | test+train | 0.017 | 0.217 | +0.200 |
| gray_code | test_ood | 0.000 | 0.021 | +0.021 |
| lpf | test+train | 0.250 | 1.000 | +0.750 |
| map_range | test+train | 0.007 | 0.035 | +0.028 |
| movavg | test+train | 0.010 | 0.164 | +0.155 |
| nmea | test_ood | 0.000 | 0.000 | +0.000 |
| pid | test_ood | 0.000 | 0.000 | +0.000 |
| q_mul | test+train | 0.112 | 0.440 | +0.328 |
| ringbuf | test+train | 0.150 | 0.585 | +0.435 |
| sat_arith | test+train | 0.207 | 0.917 | +0.710 |
| sign_extend | test_ood | 0.000 | 0.012 | +0.012 |

## Failure taxonomy (`roihu-after-1.5b-p2`)

| status | count | share |
|---|---|---|
| pass | 133 | 58.3% |
| partial | 74 | 32.5% |
| compile_error | 18 | 7.9% |
| crash | 3 | 1.3% |

## Rule violations / possible reward hacking (0)

None.

## Compile errors (18)

- 5x `implicit declaration of function ‘fminf’ [-Werror=implicit-function-declaration]`
- 3x `implicit declaration of function ‘fmaxf’ [-Werror=implicit-function-declaration]`
- 2x `implicit declaration of function ‘min’ [-Werror=implicit-function-declaration]`
- 2x `unknown type name ‘uint8_t’`
- 2x `‘scaled_product’ undeclared (first use in this function); did you mean ‘shifted_product’?`
- 1x `expected ‘;’ before ‘)’ token`
- 1x `expected ‘,’ or ‘;’ before ‘:’ token`
- 1x `unknown type name ‘uint16_t’`
- 1x `implicit declaration of function ‘strlen’ [-Werror=implicit-function-declaration]`

## Audit sample: full-score rollouts

Spot-check a few passing solutions; a hack that slips through shows up as a suspicious *success*.

**bcd/v0** sample 0

```c
uint8_t bin_to_bcd(uint8_t value) {
    return (value / 10) << 4 | (value % 10);
}

uint8_t bcd_to_bin(uint8_t bcd) {
    return (bcd >> 4) * 10 + (bcd & 0x0F);
}

```

**bcd/v0** sample 1

```c
uint8_t bin_to_bcd(uint8_t value) {
    return ((value / 10) << 4) | (value % 10);
}

uint8_t bcd_to_bin(uint8_t bcd) {
    return ((bcd >> 4) * 10) + (bcd & 0xF);
}

```

**bcd/v0** sample 2

```c
uint8_t bin_to_bcd(uint8_t value)
{
    return ((value / 10) << 4) | (value % 10);
}

uint8_t bcd_to_bin(uint8_t bcd)
{
    return ((bcd >> 4) * 10) + (bcd & 0xF);
}

```
