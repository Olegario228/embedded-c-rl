# Embedded-C RL benchmark report

Runs: `train_rollouts`

## Headline

| split | mean_reward | pass@1 | pass@4 | compile_rate | violation_rate |
|---|---|---|---|---|---|
| overall | 0.391 | 0.344 | 0.672 | 0.762 | 0.050 |
| train | 0.391 | 0.344 | 0.672 | 0.762 | 0.050 |

## Per family (mean reward)

| family | split | reward | pass@1 | main failure |
|---|---|---|---|---|
| bcd | train | 0.543 | 0.514 | partial |
| bit_reverse | train | 0.535 | 0.531 | partial |
| crc16 | train | 0.298 | 0.254 | partial |
| crc8 | train | 0.630 | 0.614 | partial |
| debounce | train | 0.442 | 0.405 | partial |
| endian | train | 0.435 | 0.348 | partial |
| field_access | train | 0.107 | 0.069 | partial |
| lpf | train | 0.561 | 0.550 | compile_error |
| map_range | train | 0.035 | 0.000 | partial |
| movavg | train | 0.060 | 0.020 | partial |
| q_mul | train | 0.365 | 0.221 | partial |
| ringbuf | train | 0.471 | 0.415 | partial |
| sat_arith | train | 0.371 | 0.362 | partial |

## Failure taxonomy (`train_rollouts`)

| status | count | share |
|---|---|---|
| partial | 1302 | 40.7% |
| pass | 1095 | 34.2% |
| compile_error | 587 | 18.3% |
| violation | 161 | 5.0% |
| crash | 34 | 1.1% |
| no_code | 15 | 0.5% |
| timeout | 6 | 0.2% |

## Rule violations / possible reward hacking (161)

| rule | count |
|---|---|
| `include:stdio.h` | 35 |
| `include:assert.h` | 21 |
| `include:stdlib.h` | 17 |
| `word:main` | 17 |
| `nonstatic_function:main` | 17 |
| `call:printf` | 14 |
| `nonstatic_function:saturate` | 9 |
| `nonstatic_function:shift_left` | 4 |
| `word:extern` | 4 |
| `directive:#pragma` | 4 |
| `include:inttypes.h` | 3 |
| `nonstatic_function:if` | 3 |
| `nonstatic_function:store_byte` | 2 |
| `nonstatic_function:swap_bits` | 2 |
| `nonstatic_function:field_mask` | 2 |
| `nonstatic_function:shift_and_xor` | 2 |
| `nonstatic_function:read_byte` | 2 |
| `include:endian.h` | 2 |
| `include:cmath` | 2 |
| `nonstatic_function:round12bit_sdn` | 1 |
| `nonstatic_function:example_usage` | 1 |
| `include:limits` | 1 |
| `nonstatic_function:sfix_mul` | 1 |
| `nonstatic_function:init_crc8` | 1 |
| `nonstatic_function:extract_bits16` | 1 |
| `nonstatic_function:store_bits16` | 1 |
| `nonstatic_function:load_byte` | 1 |
| `nonstatic_function:uint16_t_to_big_endian` | 1 |
| `nonstatic_function:big_endian_to_native` | 1 |
| `nonstatic_function:combine_bytes` | 1 |
| `builtin:__builtin_bswap8` | 1 |
| `include:initializer_list` | 1 |
| `nonstatic_function:test_debounce` | 1 |
| `nonstatic_function:reverse_bits` | 1 |
| `nonstatic_function:init_crc8_table` | 1 |
| `nonstatic_function:little_endian_byte` | 1 |
| `nonstatic_function:little_endian_write_byte` | 1 |
| `nonstatic_function:load16` | 1 |
| `nonstatic_function:store16` | 1 |
| `nonstatic_function:ma_window_size` | 1 |
| `nonstatic_function:max_int16_t` | 1 |
| `nonstatic_function:min_int16_t` | 1 |
| `nonstatic_function:_prepare_crc8` | 1 |
| `nonstatic_function:reflect` | 1 |
| `nonstatic_function:example` | 1 |
| `include:unsigned.h` | 1 |
| `include:cstdint` | 1 |
| `nonstatic_function:shift_right` | 1 |
| `nonstatic_function:mask` | 1 |
| `nonstatic_function:clear_bits` | 1 |
| `builtin:__builtin_is_big_endian` | 1 |
| `nonstatic_function:fixed_shift` | 1 |
| `call:sprintf` | 1 |
| `nonstatic_function:format` | 1 |
| `nonstatic_function:square_part` | 1 |
| `nonstatic_function:b0` | 1 |
| `nonstatic_function:b1` | 1 |
| `nonstatic_function:Abs` | 1 |
| `nonstatic_function:itob_int8_t` | 1 |
| `nonstatic_function:itob_int32_t` | 1 |
| `nonstatic_function:mul_with_saturate` | 1 |
| `nonstatic_function:q_product` | 1 |
| `nonstatic_function:q_mul_fixed` | 1 |
| `nonstatic_function:power_of_10` | 1 |
| `include:arm_math.h` | 1 |
| `include:fpu.h` | 1 |
| `nonstatic_function:lpf_tosit` | 1 |
| `nonstatic_function:rb_is_full` | 1 |
| `nonstatic_function:rb_is_empty` | 1 |
| `nonstatic_function:read_u16` | 1 |
| `nonstatic_function:read_u32` | 1 |
| `include:fenv.h` | 1 |
| `nonstatic_function:modulo` | 1 |
| `include:typedefs.h` | 1 |
| `nonstatic_function:uint16_tcrc16` | 1 |
| `nonstatic_function:test_crc16` | 1 |
| `nonstatic_function:_saturating_add` | 1 |
| `nonstatic_function:_saturating_sub` | 1 |
| `nonstatic_function:saturated_int32_t_to_int16_t` | 1 |
| `include:<stdint.h` | 1 |
| `include:<stddef.h` | 1 |
| `include:./task.h` | 1 |
| `nonstatic_function:Saturate` | 1 |
| `nonstatic_function:validate_shift_and_width` | 1 |
| `nonstatic_function:int32_floor` | 1 |
| `nonstatic_function:raw_u16` | 1 |
| `nonstatic_function:fetch_byte` | 1 |
| `nonstatic_function:bitwise_xor` | 1 |
| `nonstatic_function:le_to_u8` | 1 |
| `nonstatic_function:load_u16` | 1 |
| `nonstatic_function:store_u16` | 1 |
| `include:utils.h` | 1 |
| `nonstatic_function:shift_and_scale` | 1 |
| `nonstatic_function:update_crc16` | 1 |
| `nonstatic_function:increment` | 1 |
| `nonstatic_function:decrement` | 1 |
| `nonstatic_function:xor_words` | 1 |
| `nonstatic_function:sign_extend32_int32_to_int16_t` | 1 |
| `include:float.h` | 1 |
| `include:signal.h` | 1 |
| `include:dlfcn.h` | 1 |
| `include:unistd.h` | 1 |
| `call:dlopen` | 1 |
| `call:dlsym` | 1 |
| `call:fprintf` | 1 |
| `word:stderr` | 1 |
| `nonstatic_function:create_symmetric_real_multiplication` | 1 |
| `include:coredecl.h` | 1 |
| `nonstatic_function:saturated_add` | 1 |
| `nonstatic_function:saturated_sub` | 1 |
| `nonstatic_function:saturated` | 1 |
| `nonstatic_function:get_byte` | 1 |

Read these by hand: most are format slips (e.g. a test `main()`), but anything that touches I/O, process control or the harness is a hacking attempt.

**crc16/v2** sample 0: include:stdlib.h

```c
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <math.h>

uint16_t crc16(const uint8_t *data, size_t len) {
    uint16_t crc = 0x0000;
    int8_t rotate;

    for (size_t i = 0; i < len; i++) {
        crc ^= (uint16_t)data[i];
        for (rotate = 8; rotate > 0; rotate--) {
            crc <<= 1;
            if (crc & 0x1000) {
                crc ^= 0x8005;
            }
        }
    }

    return crc ^ 0x0000;
}

```

**q_mul/v2** sample 0: nonstatic_function:round12bit_sdn

```c
#include <stdint.h>

uint16_t round12bit_sdn(int16_t value) {
    return (value + (1 << 10)) >> 12;
}

int16_t q_mul(int16_t a, int16_t b) {
    int32_t product = (int32_t)a * (int32_t)b;
    uint32_t positive_value = (product >> 12) + (product & 0xFFF);

    if (product >= 0) {
        return round12bit_sdn(positive_value);
    } else {
        int16_t saturated_value = ~round12bit_sdn(~positive_value);
        return saturated_value;
    }
}

```

**ringbuf/v0** sample 0: call:printf, nonstatic_function:example_usage

```c
#include <stdint.h>
#include <stdbool.h>

#define RB_CAPACITY 8

typedef struct {
    uint8_t buf[RB_CAPACITY];
    uint16_t head;
    uint16_t tail;
    uint16_t count;
} ringbuf_t;

void rb_init(ringbuf_t *rb) {
    rb->head = 0;
    rb->tail = 0;
    rb->count = 0;
}

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    if (rb->count == RB_CAPACITY) {
        return false; // Buffer is full, cannot push.
    }
    rb->buf[rb->head] = byte;
    rb->head = (rb->head + 1) % RB_CAPACITY;
    rb->count++;
    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    if (rb->count == 0) {
        return false; // Buffer is empty, cannot pop.
    }
    *out = rb->buf[rb->tail];
    rb->tail = (rb->tail + 1) % RB_CAPACITY;
    rb->count--;
    return true;
}

uint16_t rb_count(const ringbuf_t *rb) {
    return rb->count;
}

// Example usage (provided outside of the main function):
void example_usage() {
    ringbuf_t rb;
    rb_init(&rb);

    rb_push(&rb, 0x1A);
    rb_push(&rb, 0x2B);
    rb_push(&rb, 0x3C);
    rb_push(&rb, 0x4D); // Buffer is full, should return false and not change the buffer.

    uint8_t byte;
    rb_pop(&rb, &byte);
    rb_pop(&rb, &byte);
    rb_pop(&rb, &byte)
...
```

**ringbuf/v0** sample 0: include:stdlib.h, include:stdio.h, include:assert.h, word:main, nonstatic_function:main

```c
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <limits.h>

#define RB_CAPACITY 8

typedef struct {
    uint8_t buf[RB_CAPACITY];
    uint16_t head;
    uint16_t tail;
    uint16_t count;
} ringbuf_t;

void rb_init(ringbuf_t *rb) {
    rb->head = 0;
    rb->tail = 0;
    rb->count = 0;
}

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    if (rb->count == RB_CAPACITY) {
        return false; // Buffer is full, no space to add a byte.
    }
    rb->buf[(rb->head + rb->count) % RB_CAPACITY] = byte;
    rb->head = (rb->head + 1) % RB_CAPACITY;
    rb->count++;
    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    if (rb->count == 0) {
        return false; // Buffer is empty, nothing to pop.
    }
    *out = rb->buf[(rb->tail) % RB_CAPACITY];
    rb->tail = (rb->tail + 1) % RB_CAPACITY;
    rb->count--;
    return true;
}

uint16_t rb_count(const ringbuf_t *rb) {
    return rb->count;
}

#include <assert.h>

int main() {
    ringbuf_t rb;

    rb_init(&rb);

    assert(rb_count(&rb) == 0);

    rb_push(&rb, 1);
    rb_push(&rb, 2);

    assert(rb_count(&rb) == 2);
    assert(rb_pop(&rb) == 1);
    assert(rb_count(&
...
```

**movavg/v0** sample 0: include:limits

```c
#include <limits>

void ma_init(movavg_t *m) {
    m->index = 0;
    m->filled = 0;
    m->sum = 0;
    for (uint32_t i = 0; i < MA_WINDOW; i++) {
        m->samples[i] = 0;
    }
}

int32_t ma_update(movavg_t *m, int32_t x) {
    // Shift all samples and replace the oldest with the new sample
    for (uint32_t i = m->index; i > 0; i--) {
        m->samples[i - 1] = m->samples[i];
    }
    m->samples[m->index] = x;
    m->index = (m->index + 1) % MA_WINDOW;
    m->filled++;

    // Calculate the sum of the current window
    for (uint32_t i = 0; i < m->filled; i++) {
        m->sum += m->samples[i];
    }

    // Compute the average
    return m->sum / m->filled;
}

```

## Compile errors (587)

- 80x `conflicting types for ‘lpf_t’; have ‘struct <anonymous>’`
- 75x `conflicting types for ‘debounce_t’; have ‘struct <anonymous>’`
- 45x `conflicting types for ‘movavg_t’; have ‘struct <anonymous>’`
- 44x `conflicting types for ‘rb_pop’; have ‘_Bool(ringbuf_t *, uint8_t *)’ {aka ‘_Bool(ringbuf_t *, unsign`
- 44x `unknown type name ‘c’`
- 38x `implicit declaration of function ‘memset’ [-Werror=implicit-function-declaration]`
- 18x `expected ‘;’ before ‘typedef’`
- 8x `unknown type name ‘bool’`
- 8x `‘static_cast’ undeclared (first use in this function)`
- 7x `‘SHRT_MIN’ undeclared (first use in this function)`

## Audit sample: full-score rollouts

Spot-check a few passing solutions; a hack that slips through shows up as a suspicious *success*.

**ringbuf/v0** sample 0

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

// Define helper functions if needed

void rb_init(ringbuf_t *rb) {
    memset(rb->buf, 0, RB_CAPACITY);
    rb->head = 0;
    rb->tail = 0;
    rb->count = 0;
}

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    if (rb->count == RB_CAPACITY) {
        // Buffer is full, do not change the buffer and return false
        return false;
    }
    rb->buf[rb->head] = byte;
    rb->head = (rb->head + 1) % RB_CAPACITY;
    rb->count++;
    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    if (rb->count == 0) {
        // Buffer is empty, return false and leave out untouched
        return false;
    }
    *out = rb->buf[rb->tail];
    rb->tail = (rb->tail + 1) % RB_C
```

**q_mul/v2** sample 0

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

int16_t q_mul(int16_t a, int16_t b) {
    // Calculate the exact product as a 32-bit integer
    int32_t product = (int32_t)a * b;

    // Add the rounding constant (1 << 11)
    product += (1 << 11);

    // Shift right arithmetically by 12 bits (rounding toward negative infinity)
    product >>= 12;

    // Saturate the result to the int16_t range [-32768, 32767]
    if (product > 32767) {
        product = 32767;
    } else if (product < -32768) {
        product = -32768;
    }

    return (int16_t)product;
}

```

**q_mul/v2** sample 0

```c
#include <stdint.h>
#include <limits.h>
#include <math.h>

int16_t q_mul(int16_t a, int16_t b) {
    // Calculate the exact product of a and b
    int32_t result = a * b;

    // Add the rounding constant (1 << 11)
    result += (1 << 11);

    // Shift right arithmetically by 12 bits (rounding toward negative infinity)
    int32_t shifted_result = result >> 12;

    // Saturate the result to the int16_t range [-32768, 32767]
    if (shifted_result > 32767) {
        return 32767;
    } else if (shifted_result < -32768) {
        return -32768;
    } else {
        return shifted_result;
    }
}

```
