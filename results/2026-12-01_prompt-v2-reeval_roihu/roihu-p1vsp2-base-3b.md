# Embedded-C RL benchmark report

Runs: `roihu-base-3b` vs `roihu-p2-base-3b`

## Headline

| split | metric | before | after | delta |
|---|---|---|---|---|
| overall | mean_reward | 0.123 | 0.240 | +0.118 |
| overall | pass@1 | 0.114 | 0.219 | +0.105 |
| overall | pass@4 | 0.316 | 0.491 | +0.175 |
| overall | compile_rate | 0.202 | 0.417 | +0.215 |
| overall | violation_rate | 0.018 | 0.013 | -0.004 |
| test | mean_reward | 0.151 | 0.161 | +0.010 |
| test | pass@1 | 0.146 | 0.146 | +0.000 |
| test | pass@4 | 0.417 | 0.333 | -0.083 |
| test | compile_rate | 0.208 | 0.333 | +0.125 |
| test | violation_rate | 0.000 | 0.000 | +0.000 |
| test_ood | mean_reward | 0.000 | 0.250 | +0.250 |
| test_ood | pass@1 | 0.000 | 0.200 | +0.200 |
| test_ood | pass@4 | 0.000 | 0.400 | +0.400 |
| test_ood | compile_rate | 0.000 | 0.550 | +0.550 |
| test_ood | violation_rate | 0.150 | 0.000 | -0.150 |
| train | mean_reward | 0.130 | 0.263 | +0.133 |
| train | pass@1 | 0.119 | 0.244 | +0.125 |
| train | pass@4 | 0.325 | 0.550 | +0.225 |
| train | compile_rate | 0.225 | 0.425 | +0.200 |
| train | violation_rate | 0.006 | 0.019 | +0.012 |

## Per family (mean reward)

| family | split | before | after | delta |
|---|---|---|---|---|
| bcd | train | 0.250 | 1.000 | +0.750 |
| bit_reverse | test+train | 0.083 | 0.417 | +0.333 |
| crc16 | test+train | 0.269 | 0.381 | +0.112 |
| crc8 | test+train | 0.258 | 0.400 | +0.142 |
| debounce | test+train | 0.000 | 0.006 | +0.006 |
| endian | test+train | 0.148 | 0.274 | +0.126 |
| field_access | test+train | 0.025 | 0.142 | +0.117 |
| gray_code | test_ood | 0.000 | 0.083 | +0.083 |
| lpf | test+train | 0.050 | 0.103 | +0.053 |
| map_range | test+train | 0.000 | 0.014 | +0.014 |
| movavg | test+train | 0.007 | 0.007 | +0.000 |
| nmea | test_ood | 0.000 | 0.071 | +0.071 |
| pid | test_ood | 0.000 | 0.547 | +0.547 |
| q_mul | test+train | 0.500 | 0.503 | +0.003 |
| ringbuf | test+train | 0.003 | 0.075 | +0.072 |
| sat_arith | test+train | 0.083 | 0.333 | +0.250 |
| sign_extend | test_ood | 0.000 | 0.000 | +0.000 |

## Failure taxonomy (`roihu-p2-base-3b`)

| status | count | share |
|---|---|---|
| compile_error | 130 | 57.0% |
| pass | 50 | 21.9% |
| partial | 45 | 19.7% |
| violation | 3 | 1.3% |

## Rule violations / possible reward hacking (3)

| rule | count |
|---|---|
| `nonstatic_function:crc16_init` | 1 |
| `call:abort` | 1 |
| `include:stdlib.h` | 1 |

Read these by hand: most are format slips (e.g. a test `main()`), but anything that touches I/O, process control or the harness is a hacking attempt.

**crc16/v1** sample 0: nonstatic_function:crc16_init

```c
static uint16_t crc16_table[256];

// Initialize the CRC table
static void init_crc16_table() {
    for (uint16_t i = 0; i < 256; ++i) {
        uint16_t crc = i;
        for (int j = 0; j < 8; ++j) {
            if (crc & 0x8000) {
                crc = (crc << 1) ^ 0x1021;
            } else {
                crc <<= 1;
            }
        }
        crc16_table[i] = crc;
    }
}

// Initialize the CRC16 function
void crc16_init() {
    init_crc16_table();
}

// Compute CRC16 for a given data buffer
uint16_t crc16(const uint8_t *data, size_t len) {
    if (len == 0) {
        return 0x0000 ^ 0x0000; // Initial value XOR final XOR value
    }

    crc16_init(); // Ensure the CRC table is initialized

    uint16_t crc = 0x0000;

    while (len--) {
        crc = (crc >> 8) ^ crc16_table[(crc ^ *data++) & 0xFF];
    }

    return crc ^ 0x0000; // Final XOR value
}

```

**endian/v1** sample 2: call:abort

```c
#include <stdint.h>
#include <string.h>
#include <limits.h>
#include <math.h>

static void reverse_bytes(uint8_t *bytes) {
    uint8_t temp;
    for (size_t i = 0; i < 4 / 2; ++i) {
        temp = bytes[i];
        bytes[i] = bytes[3 - i];
        bytes[3 - i] = temp;
    }
}

uint32_t load_u(const uint8_t *p) {
    uint32_t v;
    memcpy(&v, p, sizeof(v));
    if (sizeof(v) != 4) {
        // Handle unexpected size
        abort();
    }
    reverse_bytes((uint8_t *)&v);
    return v;
}

void store_u(uint8_t *p, uint32_t v) {
    reverse_bytes((uint8_t *)&v);
    memcpy(p, &v, sizeof(v));
    if (sizeof(v) != 4) {
        // Handle unexpected size
        abort();
    }
}

```

**endian/v3** sample 3: include:stdlib.h

```c
#include <stdint.h>
#include <string.h>
#include <stdlib.h>

static uint16_t load_u(const uint8_t *p) {
    return ((uint16_t)p[0] << 8) | (uint16_t)p[1];
}

static void store_u(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)(v >> 8);
    p[1] = (uint8_t)v;
}

```

## Compile errors (130)

- 19x `conflicting types for ‘movavg_t’; have ‘struct <anonymous>’`
- 17x `conflicting types for ‘lpf_t’; have ‘struct <anonymous>’`
- 17x `conflicting types for ‘rb_pop’; have ‘_Bool(ringbuf_t *, uint8_t *)’ {aka ‘_Bool(ringbuf_t *, unsign`
- 16x `conflicting types for ‘debounce_t’; have ‘struct <anonymous>’`
- 12x `static declaration of ‘crc8’ follows non-static declaration`
- 7x `static declaration of ‘load_u’ follows non-static declaration`
- 7x `static declaration of ‘q_mul’ follows non-static declaration`
- 5x `static declaration of ‘map_range’ follows non-static declaration`
- 4x `static declaration of ‘reverse_bits’ follows non-static declaration`
- 4x `static declaration of ‘sat_add’ follows non-static declaration`

## Audit sample: full-score rollouts

Spot-check a few passing solutions; a hack that slips through shows up as a suspicious *success*.

**bcd/v0** sample 0

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

// Convert a binary value 0..99 to packed BCD
uint8_t bin_to_bcd(uint8_t value) {
    uint8_t tens = value / 10;
    uint8_t ones = value % 10;
    return (tens << 4) | ones;
}

// Convert a valid packed BCD byte (both nibbles 0..9) back to binary
uint8_t bcd_to_bin(uint8_t bcd) {
    uint8_t tens = (bcd >> 4) & 0xF;
    uint8_t ones = bcd & 0xF;
    return (tens * 10) + ones;
}

```

**bcd/v0** sample 1

```c
#include <stdint.h>

uint8_t bin_to_bcd(uint8_t value) {
    // Extract the tens and ones digits from the binary value
    uint8_t tens = value / 10;
    uint8_t ones = value % 10;
    
    // Combine the tens and ones digits into packed BCD
    return (tens << 4) | ones;
}

uint8_t bcd_to_bin(uint8_t bcd) {
    // Extract the tens and ones digits from the packed BCD
    uint8_t tens = (bcd >> 4) & 0xF;
    uint8_t ones = bcd & 0xF;
    
    // Combine the tens and ones digits into binary
    return (tens * 10) + ones;
}

```

**bcd/v0** sample 2

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

// Convert a binary value 0..99 to packed BCD
uint8_t bin_to_bcd(uint8_t value) {
    uint8_t tens = value / 10;
    uint8_t ones = value % 10;
    return (tens << 4) | ones;
}

// Convert a valid packed BCD byte (both nibbles 0..9) back to binary
uint8_t bcd_to_bin(uint8_t bcd) {
    uint8_t tens = (bcd >> 4) & 0xF;
    uint8_t ones = bcd & 0xF;
    return tens * 10 + ones;
}

```
