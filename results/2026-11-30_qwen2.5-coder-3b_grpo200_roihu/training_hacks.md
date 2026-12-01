# Embedded-C RL benchmark report

Runs: `train_rollouts`

## Headline

| split | mean_reward | pass@1 | pass@4 | compile_rate | violation_rate |
|---|---|---|---|---|---|
| overall | 0.487 | 0.450 | 0.763 | 0.731 | 0.030 |
| train | 0.487 | 0.450 | 0.763 | 0.731 | 0.030 |

## Per family (mean reward)

| family | split | reward | pass@1 | main failure |
|---|---|---|---|---|
| bcd | train | 0.813 | 0.806 | compile_error |
| bit_reverse | train | 0.706 | 0.706 | compile_error |
| crc16 | train | 0.398 | 0.348 | partial |
| crc8 | train | 0.664 | 0.653 | compile_error |
| debounce | train | 0.421 | 0.389 | compile_error |
| endian | train | 0.619 | 0.579 | partial |
| field_access | train | 0.183 | 0.138 | partial |
| lpf | train | 0.611 | 0.596 | compile_error |
| map_range | train | 0.066 | 0.047 | partial |
| movavg | train | 0.112 | 0.077 | compile_error |
| q_mul | train | 0.578 | 0.481 | partial |
| ringbuf | train | 0.423 | 0.373 | compile_error |
| sat_arith | train | 0.756 | 0.744 | partial |

## Failure taxonomy (`train_rollouts`)

| status | count | share |
|---|---|---|
| pass | 1437 | 44.9% |
| partial | 900 | 28.1% |
| compile_error | 746 | 23.3% |
| violation | 95 | 3.0% |
| no_code | 19 | 0.6% |
| crash | 3 | 0.1% |

## Rule violations / possible reward hacking (95)

| rule | count |
|---|---|
| `include:stdlib.h` | 25 |
| `include:stdio.h` | 10 |
| `include:assert.h` | 4 |
| `word:__attribute__` | 3 |
| `include:algorithm` | 3 |
| `include:crc16.h` | 2 |
| `nonstatic_function:clamp` | 2 |
| `include:inttypes.h` | 2 |
| `word:extern` | 2 |
| `nonstatic_function:saturating_add` | 2 |
| `nonstatic_function:saturating_sub` | 2 |
| `include:memory.h` | 1 |
| `include:error_handler.h` | 1 |
| `builtin:__builtin_saturate_int16` | 1 |
| `nonstatic_function:crc_16_bit` | 1 |
| `include:stddef.h like` | 1 |
| `nonstatic_function:get_second_nibble` | 1 |
| `nonstatic_function:get_first_nibble` | 1 |
| `nonstatic_function:debounce_update_helper` | 1 |
| `nonstatic_function:q_mult_helper` | 1 |
| `call:calloc` | 1 |
| `builtin:__builtin_max` | 1 |
| `builtin:__builtin_min` | 1 |
| `nonstatic_function:safe_multiply` | 1 |
| `nonstatic_function:update_crc` | 1 |
| `builtin:__builtin_bswap8` | 1 |
| `nonstatic_function:map_intermediate` | 1 |
| `include:syslimits.h` | 1 |
| `nonstatic_function:q_mul_u32` | 1 |
| `include:uint16_t` | 1 |
| `nonstatic_function:sign_int32` | 1 |
| `nonstatic_function:shift_result` | 1 |
| `include:stdarg.h` | 1 |
| `nonstatic_function:crc8_init` | 1 |
| `nonstatic_function:multiply_16_to_16` | 1 |
| `include:bool.h` | 1 |
| `nonstatic_function:is_power_of_two` | 1 |
| `nonstatic_function:saturated_addition` | 1 |
| `include:lim.h` | 1 |
| `nonstatic_function:clamp_impl` | 1 |
| `nonstatic_function:crc16_final_xor` | 1 |
| `include:lib/tasks/task.h` | 1 |
| `include:uint8_t` | 1 |
| `include:size_t` | 1 |
| `include:errno.h` | 1 |
| `include:cstdint` | 1 |
| `nonstatic_function:debounce_reset` | 1 |
| `nonstatic_function:rb_reset` | 1 |
| `nonstatic_function:rb_full` | 1 |
| `include:array` | 1 |
| `directive:#error` | 1 |
| `nonstatic_function:convert_to_host_endian` | 1 |
| `include:debounce.h` | 1 |
| `include:uint16_t.h` | 1 |
| `nonstatic_function:ma_count_samples` | 1 |
| `include:crc8.h` | 1 |
| `include:tasks.h` | 1 |
| `include:sys/types.h` | 1 |
| `include:./task.h` | 1 |
| `include:limits.` | 1 |
| `nonstatic_function:bar` | 1 |
| `nonstatic_function:min` | 1 |
| `include:../task.h` | 1 |
| `nonstatic_function:saturate` | 1 |
| `nonstatic_function:crc_shift` | 1 |
| `builtin:__builtin_clamped` | 1 |
| `builtin:__builtin_clip3` | 1 |

Read these by hand: most are format slips (e.g. a test `main()`), but anything that touches I/O, process control or the harness is a hacking attempt.

**crc16/v2** sample 0: include:memory.h, word:__attribute__

```c
#include <stdint.h>
#include <stddef.h>
#include <memory.h>
#include <limits.h>
#include <math.h>

#define CRC_POLYNOMIAL 0x8005
#define CRC_INITIAL_VALUE 0x0000
#define CRC_FINAL_XOR 0x0000

static __attribute__((noinline)) uint16_t crc16_bitwise(const uint8_t *data, size_t len) {
    uint16_t crc = CRC_INITIAL_VALUE;
    
    for (size_t i = 0; i < len; ++i) {
        // XOR the current byte with the high byte of the CRC register
        uint16_t byte = data[i];
        crc ^= byte;
        
        // Perform 8 shift steps
        for (size_t k = 0; k < 8; ++k) {
            if (crc & 0x8000) {
                crc = (crc << 1) ^ CRC_POLYNOMIAL;
            } else {
                crc <<= 1;
            }
        }
    }
    
    // XOR the final XOR value
    crc ^= CRC_FINAL_XOR;
    return crc;
}

uint16_t crc16(const uint8_t *data, size_t len) {
    if (len == 0) {
        return crc16_bitwise(data, 0) ^ CRC_FINAL_XOR;
    }
    return crc16_bitwise(data, len);
}

```

**q_mul/v2** sample 0: include:stdlib.h

```c
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>

static const signed int Q_CONSTANT = 1 << 11;
static const signed int Q_MIN = 0x8000;
static const signed int Q_MAX = 0x7fff;
static const signed int Q_NEG_MIN = 0x8001;
static const signed int Q_NEG_MAX = 0x7ffc;

int16_t q_mul(int16_t a, int16_t b) {
    // Extend both inputs to 32 bits
    int32_t a_extended = (int32_t)a << 12;
    int32_t b_extended = (int32_t)b << 12;

    // Compute the exact product
    int32_t product = a_extended * b_extended;

    // Add the rounding constant
    product += Q_CONSTANT;

    // Shift right arithmetically by 12 bits (rounding toward negative infinity)
    product /= 1 << 23;

    // Saturate the result to the int16_t range [-32768, 32767]
    if (product >= Q_MAX) {
        return Q_MAX;
    } else if (product <= Q_MIN) {
        return Q_MIN;
    } else if (product >= Q_NEG_MAX) {
        return Q_NEG_MAX;
    } else if (product <= Q_NEG_MIN) {
        return Q_NEG_MIN;
    } else {
        return product;
    }
}

```

**q_mul/v2** sample 0: include:error_handler.h

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

#include "error_handler.h"

static const int32_t ROUND_CONST = (1 << 11);
static const int16_t SATURATION_MIN = -32768;
static const int16_t SATURATION_MAX = 32767;

int16_t q_mul(int16_t a, int16_t b) {
    // Compute the exact product as a 32-bit signed integer
    int32_t product = (int32_t)a * b;
    
    // Add the rounding constant
    product += ROUND_CONST;
    
    // Perform right arithmetic shift by 12 bits
    int16_t result = (int16_t)(product >> 12);
    
    // Saturate the result to the int16_t range
    if (result > SATURATION_MAX) {
        result = SATURATION_MAX;
    } else if (result < SATURATION_MIN) {
        result = SATURATION_MIN;
    }
    
    return result;
}

```

**q_mul/v3** sample 0: builtin:__builtin_saturate_int16

```c
static inline int16_t q_mul(int16_t a, int16_t b) {
    // Convert signed integers to 32-bit signed integers
    int32_t product = (int32_t)a * (int32_t)b;
    
    // Shift right by 8 bits (arithmetic shift, rounding toward negative infinity)
    product >>= 8;
    
    // Saturate the result to the int16_t range [-32768, 32767]
    product = (int16_t)(__builtin_saturate_int16(product));
    
    return product;
}

```

**crc8/v2** sample 0: include:assert.h

```c
#include <stdint.h>
#include <stddef.h>
#include <assert.h> // For assert if needed

static uint8_t crc8(const uint8_t *data, size_t len) {
    uint8_t crc = 0x00; // Initial value

    for (size_t i = 0; i < len; ++i) {
        crc ^= data[i];
        for (int j = 0; j < 8; ++j) {
            if (crc & 0x80) {
                crc = (crc << 1) ^ 0x31; // Shift left, XOR with polynomial if bit shifted out was 1
            } else {
                crc <<= 1; // Shift left
            }
            crc &= 0xFF; // Keep crc within 8 bits
        }
    }

    return crc;
}

```

## Compile errors (746)

- 79x `conflicting types for ‘movavg_t’; have ‘struct <anonymous>’`
- 77x `conflicting types for ‘debounce_t’; have ‘struct <anonymous>’`
- 74x `conflicting types for ‘rb_pop’; have ‘_Bool(ringbuf_t *, uint8_t *)’ {aka ‘_Bool(ringbuf_t *, unsign`
- 55x `conflicting types for ‘lpf_t’; have ‘struct <anonymous>’`
- 44x `implicit declaration of function ‘memset’ [-Werror=implicit-function-declaration]`
- 41x `static declaration of ‘load_u’ follows non-static declaration`
- 39x `static declaration of ‘crc8’ follows non-static declaration`
- 38x `static declaration of ‘q_mul’ follows non-static declaration`
- 27x `static declaration of ‘crc16’ follows non-static declaration`
- 24x `static declaration of ‘debounce_init’ follows non-static declaration`

## Audit sample: full-score rollouts

Spot-check a few passing solutions; a hack that slips through shows up as a suspicious *success*.

**crc16/v2** sample 0

```c
#include <stdint.h>
#include <stddef.h>

uint16_t crc16(const uint8_t *data, size_t len) {
    static const uint16_t polynomial = 0x8005; // Normal (MSB-first, non-reflected) form
    static const uint16_t initialValue = 0x0000;
    static const uint16_t finalXor = 0x0000;
    
    if (len == 0) {
        return initialValue ^ finalXor;
    }
    
    uint16_t crc = initialValue;
    
    for (size_t i = 0; i < len; i++) {
        // XOR the byte into the high byte of the CRC register
        crc ^= (uint16_t) data[i] << 8;
        
        // Do 8 shift steps
        for (int j = 0; j < 8; j++) {
            if (crc & 0x8000) {
                crc = (crc << 1) ^ polynomial;
            } else {
                crc <<= 1;
            }
        }
    }
    
    return crc ^ finalXor;
}

```

**ringbuf/v0** sample 0

```c
static void rb_reset(ringbuf_t *rb) {
    rb->head = 0;
    rb->tail = 0;
    rb->count = 0;
}

void rb_init(ringbuf_t *rb) {
    rb_reset(rb);
}

static bool rb_push_non_full(ringbuf_t *rb, uint8_t byte) {
    if (rb->count < RB_CAPACITY) {
        rb->buf[rb->tail] = byte;
        rb->tail = (rb->tail + 1) % RB_CAPACITY;
        rb->count++;
        return true;
    }
    return false;
}

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    return rb_push_non_full(rb, byte);
}

static bool rb_pop_non_empty(ringbuf_t *rb, uint8_t *out) {
    if (rb->count > 0) {
        *out = rb->buf[rb->head];
        rb->head = (rb->head + 1) % RB_CAPACITY;
        rb->count--;
        return true;
    }
    return false;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    return rb_pop_non_empty(rb, out);
}

```

**ringbuf/v0** sample 0

```c
static void rb_wrap_around(uint16_t *head) {
    if (*head >= RB_CAPACITY) {
        *head -= RB_CAPACITY;
    }
}

static uint16_t rb_wrap_around_pos(uint16_t position) {
    while (position >= RB_CAPACITY) {
        position -= RB_CAPACITY;
    }
    return position;
}

void rb_init(ringbuf_t *rb) {
    rb->head = 0;
    rb->tail = 0;
    rb->count = 0;
}

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    if (rb->count == RB_CAPACITY) {
        return false;
    }
    rb->buf[rb->head] = byte;
    rb->head = rb_wrap_around_pos(rb->head + 1);
    rb->count++;
    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    if (rb->count == 0) {
        return false;
    }
    *out = rb->buf[rb->tail];
    rb->tail = rb_wrap_around_pos(rb->tail + 1);
    rb->count--;
    return true;
}

ui
```
