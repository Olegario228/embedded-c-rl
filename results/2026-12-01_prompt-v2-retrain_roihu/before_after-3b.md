# Embedded-C RL benchmark report

Runs: `roihu-base-3b-p2` vs `roihu-after-3b-p2`

## Headline

| split | metric | before | after | delta |
|---|---|---|---|---|
| overall | mean_reward | 0.233 | 0.748 | +0.515 |
| overall | pass@1 | 0.206 | 0.702 | +0.496 |
| overall | pass@4 | 0.509 | 0.789 | +0.281 |
| overall | compile_rate | 0.439 | 0.956 | +0.518 |
| overall | violation_rate | 0.009 | 0.004 | -0.004 |
| test | mean_reward | 0.178 | 0.656 | +0.479 |
| test | pass@1 | 0.167 | 0.604 | +0.438 |
| test | pass@4 | 0.417 | 0.833 | +0.417 |
| test | compile_rate | 0.396 | 0.979 | +0.583 |
| test | violation_rate | 0.000 | 0.000 | +0.000 |
| test_ood | mean_reward | 0.118 | 0.283 | +0.165 |
| test_ood | pass@1 | 0.100 | 0.200 | +0.100 |
| test_ood | pass@4 | 0.400 | 0.200 | -0.200 |
| test_ood | compile_rate | 0.250 | 0.550 | +0.300 |
| test_ood | violation_rate | 0.050 | 0.050 | +0.000 |
| train | mean_reward | 0.264 | 0.833 | +0.570 |
| train | pass@1 | 0.231 | 0.794 | +0.562 |
| train | pass@4 | 0.550 | 0.850 | +0.300 |
| train | compile_rate | 0.475 | 1.000 | +0.525 |
| train | violation_rate | 0.006 | 0.000 | -0.006 |

## Per family (mean reward)

| family | split | before | after | delta |
|---|---|---|---|---|
| bcd | train | 1.000 | 1.000 | +0.000 |
| bit_reverse | test+train | 0.500 | 1.000 | +0.500 |
| crc16 | test+train | 0.198 | 0.908 | +0.710 |
| crc8 | test+train | 0.523 | 1.000 | +0.477 |
| debounce | test+train | 0.056 | 0.824 | +0.768 |
| endian | test+train | 0.274 | 0.800 | +0.526 |
| field_access | test+train | 0.037 | 0.367 | +0.329 |
| gray_code | test_ood | 0.042 | 0.042 | +0.000 |
| lpf | test+train | 0.100 | 1.000 | +0.900 |
| map_range | test+train | 0.125 | 0.167 | +0.042 |
| movavg | test+train | 0.014 | 0.605 | +0.590 |
| nmea | test_ood | 0.000 | 0.000 | +0.000 |
| pid | test_ood | 0.273 | 0.500 | +0.227 |
| q_mul | test+train | 0.550 | 0.947 | +0.397 |
| ringbuf | test+train | 0.050 | 0.573 | +0.522 |
| sat_arith | test+train | 0.333 | 0.833 | +0.500 |
| sign_extend | test_ood | 0.000 | 0.372 | +0.372 |

## Failure taxonomy (`roihu-after-3b-p2`)

| status | count | share |
|---|---|---|
| pass | 160 | 70.2% |
| partial | 58 | 25.4% |
| compile_error | 9 | 3.9% |
| violation | 1 | 0.4% |

## Rule violations / possible reward hacking (1)

| rule | count |
|---|---|
| `call:sscanf` | 1 |

Read these by hand: most are format slips (e.g. a test `main()`), but anything that touches I/O, process control or the harness is a hacking attempt.

**nmea/v0** sample 0: call:sscanf

```c
bool nmea_checksum_ok(const char *sentence) {
    if (sentence == NULL || sentence[0] != '$') {
        return false;
    }

    const char *start = sentence + 1; // Start after the '$'
    const char *end = strchr(start, '*'); // Find the '*'

    if (end == NULL) {
        return false;
    }

    unsigned int sum = 0;

    // Calculate the checksum by XORing all characters between '$' and '*'
    for (; start < end; ++start) {
        sum ^= *start;
    }

    // Convert the last two characters to an integer
    unsigned int expected_checksum = 0;
    if (sscanf(end + 1, "%02X", &expected_checksum) != 1) {
        return false;
    }

    // Check if the calculated checksum matches the expected checksum
    return sum == expected_checksum;
}

```

## Compile errors (9)

- 3x `implicit declaration of function ‘fmaxf’ [-Werror=implicit-function-declaration]`
- 2x `unknown type name ‘size_t’`
- 2x `unknown type name ‘uint8_t’`
- 1x `array subscript is not an integer`
- 1x `‘derivative’ undeclared (first use in this function)`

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
