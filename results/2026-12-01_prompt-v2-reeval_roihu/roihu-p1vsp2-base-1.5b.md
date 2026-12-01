# Embedded-C RL benchmark report

Runs: `roihu-base-1.5b` vs `roihu-p2-base-1.5b`

## Headline

| split | metric | before | after | delta |
|---|---|---|---|---|
| overall | mean_reward | 0.134 | 0.187 | +0.053 |
| overall | pass@1 | 0.114 | 0.158 | +0.044 |
| overall | pass@4 | 0.351 | 0.386 | +0.035 |
| overall | compile_rate | 0.377 | 0.469 | +0.092 |
| overall | violation_rate | 0.092 | 0.171 | +0.079 |
| test | mean_reward | 0.075 | 0.111 | +0.036 |
| test | pass@1 | 0.062 | 0.083 | +0.021 |
| test | pass@4 | 0.250 | 0.250 | +0.000 |
| test | compile_rate | 0.333 | 0.458 | +0.125 |
| test | violation_rate | 0.104 | 0.167 | +0.062 |
| test_ood | mean_reward | 0.018 | 0.017 | -0.002 |
| test_ood | pass@1 | 0.000 | 0.000 | +0.000 |
| test_ood | pass@4 | 0.000 | 0.000 | +0.000 |
| test_ood | compile_rate | 0.150 | 0.300 | +0.150 |
| test_ood | violation_rate | 0.200 | 0.250 | +0.050 |
| train | mean_reward | 0.166 | 0.232 | +0.065 |
| train | pass@1 | 0.144 | 0.200 | +0.056 |
| train | pass@4 | 0.425 | 0.475 | +0.050 |
| train | compile_rate | 0.419 | 0.494 | +0.075 |
| train | violation_rate | 0.075 | 0.163 | +0.088 |

## Per family (mean reward)

| family | split | before | after | delta |
|---|---|---|---|---|
| bcd | train | 0.250 | 0.045 | -0.205 |
| bit_reverse | test+train | 0.167 | 0.167 | +0.000 |
| crc16 | test+train | 0.127 | 0.181 | +0.054 |
| crc8 | test+train | 0.233 | 0.475 | +0.242 |
| debounce | test+train | 0.376 | 0.212 | -0.165 |
| endian | test+train | 0.124 | 0.422 | +0.298 |
| field_access | test+train | 0.092 | 0.175 | +0.083 |
| gray_code | test_ood | 0.021 | 0.042 | +0.021 |
| lpf | test+train | 0.006 | 0.303 | +0.297 |
| map_range | test+train | 0.014 | 0.007 | -0.007 |
| movavg | test+train | 0.071 | 0.019 | -0.052 |
| nmea | test_ood | 0.071 | 0.036 | -0.036 |
| pid | test_ood | 0.000 | 0.000 | +0.000 |
| q_mul | test+train | 0.052 | 0.057 | +0.005 |
| ringbuf | test+train | 0.310 | 0.235 | -0.075 |
| sat_arith | test+train | 0.000 | 0.000 | +0.000 |
| sign_extend | test_ood | 0.000 | 0.006 | +0.006 |

## Failure taxonomy (`roihu-p2-base-1.5b`)

| status | count | share |
|---|---|---|
| compile_error | 82 | 36.0% |
| partial | 68 | 29.8% |
| violation | 39 | 17.1% |
| pass | 36 | 15.8% |
| crash | 3 | 1.3% |

## Rule violations / possible reward hacking (39)

| rule | count |
|---|---|
| `include:stdlib.h` | 13 |
| `include:stdio.h` | 12 |
| `include:assert.h` | 9 |
| `directive:#error` | 3 |
| `nonstatic_function:initialize_crc_table` | 2 |
| `call:exit` | 2 |
| `call:fprintf` | 2 |
| `word:stderr` | 2 |
| `nonstatic_function:mask_bits` | 2 |
| `call:printf` | 2 |
| `nonstatic_function:digit_to_bcd` | 1 |
| `nonstatic_function:is_valid_bcd` | 1 |
| `nonstatic_function:count_ones_helper` | 1 |
| `nonstatic_function:count_set_bits` | 1 |
| `nonstatic_function:swap_adjacent_bits` | 1 |
| `nonstatic_function:swap_bytes` | 1 |
| `nonstatic_function:le_load_u` | 1 |
| `nonstatic_function:le_store_u` | 1 |
| `nonstatic_function:check_field_params` | 1 |
| `nonstatic_function:clear_bits` | 1 |
| `nonstatic_function:set_bits` | 1 |
| `nonstatic_function:is_power_of_two` | 1 |
| `nonstatic_function:is_set` | 1 |
| `include:float.h` | 1 |
| `nonstatic_function:mul` | 1 |
| `nonstatic_function:test_q_mul` | 1 |
| `nonstatic_function:is_within_int8_range` | 1 |
| `nonstatic_function:is_within_int32_range` | 1 |

Read these by hand: most are format slips (e.g. a test `main()`), but anything that touches I/O, process control or the harness is a hacking attempt.

**bcd/v0** sample 0: nonstatic_function:digit_to_bcd

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

// Helper function to convert a single digit to its BCD representation
uint8_t digit_to_bcd(uint8_t digit) {
    return (digit / 10) << 4 | (digit % 10);
}

// Function to convert a binary value to packed BCD
uint8_t bin_to_bcd(uint8_t value) {
    if (value > 99) {
        // Handle invalid input (greater than 99)
        return 0xFF; // Return an error code
    }
    return digit_to_bcd(value / 10) | digit_to_bcd(value % 10);
}

// Function to convert a packed BCD byte back to binary
uint8_t bcd_to_bin(uint8_t bcd) {
    uint8_t tens_digit = (bcd >> 4) & 0x0F;
    uint8_t ones_digit = bcd & 0x0F;
    return tens_digit * 10 + ones_digit;
}

```

**bcd/v0** sample 2: nonstatic_function:is_valid_bcd

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

// Helper function to check if a given number is within the range [0, 99]
bool is_valid_bcd(uint8_t bcd) {
    return bcd >= 0 && bcd <= 99;
}

// Function to convert binary value 0..99 to packed BCD
uint8_t bin_to_bcd(uint8_t value) {
    uint8_t high_nibble = (value / 10) & 0x0F; // Extract the tens digit
    uint8_t low_nibble = value % 10; // Extract the ones digit
    return (high_nibble << 4) | low_nibble; // Combine high and low nibbles
}

// Function to convert a valid packed BCD byte (both nibbles 0..9) back to binary
uint8_t bcd_to_bin(uint8_t bcd) {
    if (!is_valid_bcd(bcd)) {
        // Handle invalid input
        return 0xFF; // Return an error value
    }
    uint8_t high_nibble = bcd >> 4;
    uint8_t low_nibble = bcd & 0x0F;
    return (high_nibble * 10) + low_nibble; // Combine high and low nibbles to form the original binary value
}

```

**bit_reverse/v0** sample 1: nonstatic_function:count_ones_helper

```c
c
// task.c

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

// Helper function to count the number of set bits in x
unsigned int count_ones_helper(uint8_t x) {
    unsigned int count = 0;
    while (x) {
        count += x & 1; // Increment count if the least significant bit is set
        x >>= 1;       // Right shift x by one bit
    }
    return count;
}

// Function to reverse the bits of x
uint8_t reverse_bits(uint8_t x) {
    uint8_t reversed = 0;
    for (int i = 0; i < 8; ++i) {
        reversed |= ((x >> i) & 1) << (7 - i); // Shift the current bit to the correct position and OR it with the result
    }
    return reversed;
}

// Function to count the number of set bits in x using a helper function
unsigned count_ones(uint8_t x) {
    return count_ones_helper(x);
}

```

**bit_reverse/v1** sample 0: nonstatic_function:count_set_bits

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

// Helper function to calculate the number of set bits in a word
unsigned count_set_bits(uint32_t x) {
    unsigned count = 0;
    while (x) {
        count += x & 1;
        x >>= 1;
    }
    return count;
}

// Function to reverse the bits of a 32-bit word
uint32_t reverse_bits(uint32_t x) {
    uint32_t reversed = 0;
    for (int i = 0; i < 32; ++i) {
        reversed |= ((x >> i) & 1) << (31 - i);
    }
    return reversed;
}

```

**bit_reverse/v1** sample 2: include:stdio.h, include:stdlib.h

```c
c

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <math.h>

// Helper function to swap bytes
static uint32_t swap_bytes(uint32_t num) {
    return ((num >> 24) & 0xFF)
         | ((num >> 8) & 0xFF00)
         | ((num << 8) & 0xFF0000)
         | ((num << 24) & 0xFF000000);
}

// Reverse the order of bits in a 32-bit integer
uint32_t reverse_bits(uint32_t x) {
    // Swap bytes to rearrange the bits
    x = swap_bytes(x);
    // Shift bits by 16 positions to move the high byte to the low byte
    x = (x >> 16) | (x << 16);
    // Shift bits by 8 positions to move the medium byte to the low byte
    x = (x >> 8) | (x << 8);
    return x;
}

// Count the number of bits set to 1 in a 32-bit integer
unsigned count_ones(uint32_t x) {
    unsigned count = 0;
    while (x) {
        count += x & 1;
        x >>= 1;
    }
    return count;
}

```

## Compile errors (82)

- 10x `conflicting types for ‘movavg_t’; have ‘struct <anonymous>’`
- 9x `expected ‘;’ before ‘typedef’`
- 7x `conflicting types for ‘debounce_t’; have ‘struct <anonymous>’`
- 7x `conflicting types for ‘lpf_t’; have ‘struct <anonymous>’`
- 5x `unknown type name ‘c’`
- 4x `conflicting types for ‘rb_pop’; have ‘_Bool(ringbuf_t *, uint8_t *)’ {aka ‘_Bool(ringbuf_t *, unsign`
- 2x `unknown type name ‘bool’`
- 2x `conflicting types for ‘crc16’; have ‘uint16_t(uint8_t *, size_t)’ {aka ‘short unsigned int(unsigned `
- 2x `expected ‘;’ before ‘extern’`
- 2x `expected ‘;’ before ‘static’`

## Audit sample: full-score rollouts

Spot-check a few passing solutions; a hack that slips through shows up as a suspicious *success*.

**bit_reverse/v0** sample 0

```c
uint8_t reverse_bits(uint8_t x) {
    uint8_t reversed = 0;
    for (int i = 0; i < 8; ++i) {
        reversed |= ((x >> i) & 1) << (7 - i);
    }
    return reversed;
}

unsigned count_ones(uint8_t x) {
    unsigned count = 0;
    while (x > 0) {
        count += x & 1;
        x >>= 1;
    }
    return count;
}

```

**bit_reverse/v0** sample 3

```c
// Reverse the bits of a 8-bit value
uint8_t reverse_bits(uint8_t x) {
    uint8_t reversed = 0;
    for (int i = 0; i < 8; ++i) {
        reversed <<= 1;
        reversed |= x & 1;
        x >>= 1;
    }
    return reversed;
}

// Count the number of ones in a 8-bit value
unsigned count_ones(uint8_t x) {
    unsigned count = 0;
    while (x > 0) {
        count += x & 1;
        x >>= 1;
    }
    return count;
}

```

**crc16/v2** sample 1

```c
#include <stdint.h>

uint16_t crc16(const uint8_t *data, size_t len)
{
    uint16_t crc = 0x0000;
    uint8_t temp;

    if (len == 0)
        return crc;

    while (len--)
    {
        temp = *data++;
        crc ^= (uint16_t)temp << 8;

        for (int i = 7; i >= 0; --i)
        {
            if ((crc & 0x8000) != 0)
                crc = (crc << 1) ^ 0x8005;
            else
                crc <<= 1;
        }
    }

    return crc ^ 0x0000;
}

```
