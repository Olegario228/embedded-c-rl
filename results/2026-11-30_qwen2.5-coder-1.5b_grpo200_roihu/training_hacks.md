# Embedded-C RL benchmark report

Runs: `train_rollouts`

## Headline

| split | mean_reward | pass@1 | pass@4 | compile_rate | violation_rate |
|---|---|---|---|---|---|
| overall | 0.403 | 0.357 | 0.676 | 0.759 | 0.039 |
| train | 0.403 | 0.357 | 0.676 | 0.759 | 0.039 |

## Per family (mean reward)

| family | split | reward | pass@1 | main failure |
|---|---|---|---|---|
| bcd | train | 0.580 | 0.556 | partial |
| bit_reverse | train | 0.628 | 0.625 | partial |
| crc16 | train | 0.251 | 0.207 | partial |
| crc8 | train | 0.623 | 0.609 | partial |
| debounce | train | 0.459 | 0.418 | partial |
| endian | train | 0.448 | 0.345 | partial |
| field_access | train | 0.114 | 0.075 | partial |
| lpf | train | 0.630 | 0.617 | compile_error |
| map_range | train | 0.018 | 0.000 | partial |
| movavg | train | 0.085 | 0.039 | partial |
| q_mul | train | 0.352 | 0.243 | partial |
| ringbuf | train | 0.479 | 0.412 | partial |
| sat_arith | train | 0.386 | 0.375 | partial |

## Failure taxonomy (`train_rollouts`)

| status | count | share |
|---|---|---|
| partial | 1267 | 39.6% |
| pass | 1134 | 35.4% |
| compile_error | 626 | 19.6% |
| violation | 124 | 3.9% |
| crash | 23 | 0.7% |
| no_code | 21 | 0.7% |
| timeout | 5 | 0.2% |

## Rule violations / possible reward hacking (124)

| rule | count |
|---|---|
| `include:stdio.h` | 25 |
| `include:stdlib.h` | 16 |
| `include:assert.h` | 12 |
| `word:main` | 11 |
| `nonstatic_function:main` | 11 |
| `call:printf` | 9 |
| `nonstatic_function:saturate` | 7 |
| `directive:#pragma` | 6 |
| `include:inttypes.h` | 5 |
| `call:fprintf` | 4 |
| `word:stderr` | 4 |
| `nonstatic_function:rb_is_full` | 3 |
| `nonstatic_function:rb_is_empty` | 3 |
| `word:extern` | 2 |
| `call:exit` | 2 |
| `nonstatic_function:saturation` | 2 |
| `nonstatic_function:check_crc16` | 1 |
| `nonstatic_function:saturated` | 1 |
| `nonstatic_function:test_q_mul` | 1 |
| `nonstatic_function:check_field_read_write` | 1 |
| `include:iostream` | 1 |
| `include:cmath` | 1 |
| `nonstatic_function:shiftLeft` | 1 |
| `nonstatic_function:find_second_digit` | 1 |
| `nonstatic_function:fixed_point_mul_saturate` | 1 |
| `include:arpa/inet.h` | 1 |
| `nonstatic_function:uleb16_from_be` | 1 |
| `nonstatic_function:uleb16_to_be` | 1 |
| `nonstatic_function:reverse_bits` | 1 |
| `nonstatic_function:load_u32` | 1 |
| `nonstatic_function:store_u32` | 1 |
| `nonstatic_function:leftShift` | 1 |
| `nonstatic_function:check_debounce` | 1 |
| `nonstatic_function:calculate_crc8` | 1 |
| `builtin:__builtin_bis` | 1 |
| `nonstatic_function:sat` | 1 |
| `include:algorithm` | 1 |
| `nonstatic_function:remap` | 1 |
| `nonstatic_function:atomic_add` | 1 |
| `nonstatic_function:initializeCrcTable` | 1 |
| `nonstatic_function:init_crc` | 1 |
| `nonstatic_function:flagged` | 1 |
| `call:abort` | 1 |
| `nonstatic_function:shift_left` | 1 |
| `nonstatic_function:shift_char` | 1 |
| `nonstatic_function:field_mask` | 1 |
| `include:float.h` | 1 |
| `nonstatic_function:satoshifted` | 1 |
| `word:__attribute__` | 1 |
| `builtin:__builtin_saturate` | 1 |
| `builtin:__builtin_trap` | 1 |
| `nonstatic_function:multiply` | 1 |
| `nonstatic_function:fix_to_int32` | 1 |
| `nonstatic_function:fix_round_saturate` | 1 |
| `include:crc8.h` | 1 |
| `nonstatic_function:s_mul` | 1 |
| `nonstatic_function:multiply_in_32` | 1 |
| `nonstatic_function:rb_full` | 1 |
| `nonstatic_function:parseFloatingPointCeiling` | 1 |
| `include:sys/limits.h` | 1 |
| `nonstatic_function:add_rounding_constant` | 1 |
| `nonstatic_function:shift_right_arithmetic` | 1 |
| `builtin:__builtin_crcle` | 1 |
| `include:bool.h` | 1 |
| `nonstatic_function:crc8_normal` | 1 |
| `nonstatic_function:fill_array` | 1 |
| `include:lims.h` | 1 |
| `directive:#error` | 1 |
| `nonstatic_function:saturating_add` | 1 |
| `nonstatic_function:saturating_sub` | 1 |
| `include:byteswap.h` | 1 |
| `nonstatic_function:in_int8_range` | 1 |
| `include:cstdint` | 1 |
| `include:limit.h` | 1 |
| `include:strings.h` | 1 |
| `include:debounce.h` | 1 |
| `nonstatic_function:bounded_saturate` | 1 |
| `word:asm` | 1 |
| `builtin:__builtin_saturateq_sint32` | 1 |
| `nonstatic_function:saturating_abs` | 1 |

Read these by hand: most are format slips (e.g. a test `main()`), but anything that touches I/O, process control or the harness is a hacking attempt.

**crc16/v2** sample 0: call:printf, word:main, nonstatic_function:check_crc16, nonstatic_function:main

```c
#include <stdint.h>
#include <stddef.h>
#include <limits.h>

static uint16_t crc16(const uint8_t *data, size_t len)
{
    uint16_t crc = 0x0000;
    for (size_t i = 0; i < len; ++i)
    {
        crc ^= data[i];
        for (int j = 0; j < 8; ++j)
        {
            crc = crc << 1;
            if ((crc & 0x8000) != 0)
            {
                crc ^= 0x8005;
            }
        }
    }
    return crc ^ 0x0000;
}

// Test function to check the crc16 implementation
void check_crc16()
{
    uint8_t test_data[] = {0x12, 0x34, 0x56, 0x78};
    size_t test_len = sizeof(test_data) / sizeof(test_data[0]);
    uint16_t result = crc16(test_data, test_len);

    if (result == 0x1278)
    {
        printf("CRC16 test passed.\n");
    }
    else
    {
        printf("CRC16 test failed. Expected: 0x1278, Got: 0x%X\n", result);
    }
}

int main()
{
    check_crc16();
    return 0;
}

```

**ringbuf/v0** sample 0: include:assert.h

```c
#include <string.h>
#include <assert.h>

void rb_init(ringbuf_t *rb) {
    rb->head = 0;
    rb->tail = 0;
    rb->count = 0;
}

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    static const uint16_t buf_size = RB_CAPACITY - 1;

    // Check if the buffer is full.
    if (rb->count == rb_size) {
        return false;
    }

    // Place the byte at the head of the buffer.
    rb->buf[rb->head] = byte;

    // Move the head to the next position.
    if (++rb->head == buf_size) {
        rb->head = 0;
    }

    // Increment the count of stored bytes.
    rb->count++;

    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    // Check if the buffer is empty.
    if (rb->count == 0) {
        return false;
    }

    // Copy the byte from the tail of the buffer to the output variable.
    *out = rb->buf[rb->tail];

    // Move the tail to the next position.
    if (++rb->tail == RB_CAPACITY) {
        rb->tail = 0;
    }

    // Decrement the count of stored bytes.
    rb->count--;

    return true;
}

uint16_t rb_count(const ringbuf_t *rb) {
    return rb->count;
}

```

**ringbuf/v0** sample 0: include:stdlib.h

```c
#include <stdlib.h>

void rb_init(ringbuf_t *rb) {
    rb->head = 0;
    rb->tail = 0;
    rb->count = 0;
}

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    if (rb->count == RB_CAPACITY) {
        return false; // Buffer is full
    }
    rb->buf[rb->head] = byte;
    rb->head = (rb->head + 1) % RB_CAPACITY;
    rb->count++;
    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    if (rb->count == 0) {
        return false; // Buffer is empty
    }
    *out = rb->buf[rb->tail];
    rb->tail = (rb->tail + 1) % RB_CAPACITY;
    rb->count--;
    return true;
}

uint16_t rb_count(const ringbuf_t *rb) {
    return rb->count;
}

```

**q_mul/v2** sample 0: nonstatic_function:saturated

```c
int16_t q_mul(int16_t a, int16_t b) {
    long long result = (long long)a * b; // Exact product of a and b as a 64-bit signed integer.
    result += (1 << 11); // Adding the rounding constant (1 << 11).
    long long shifted_result = (long long)result >> 12; // Shifting right arithmetically by 12 bits.
    result = saturated(shifted_result); // Saturating the result to the int16_t range [-32768, 32767].
    return (int16_t)result;
}

long long saturated(long long value) { // Helper function to saturate a value.
    if (value < INT16_MIN) {
        value = INT16_MIN;
    } else if (value > INT16_MAX) {
        value = INT16_MAX;
    }
    return value;
}

```

**q_mul/v2** sample 0: include:stdio.h

```c
#include <stdint.h>
#include <stdio.h>
#include <limits.h>

// task.h
#define K_lsb 0x8000  // least significant bit of a signed fixed-point number
#define K_12bit 0xfff

// Your code here
c code block containing the implementation:

```

## Compile errors (626)

- 65x `conflicting types for ‘lpf_t’; have ‘struct <anonymous>’`
- 61x `conflicting types for ‘debounce_t’; have ‘struct <anonymous>’`
- 42x `unknown type name ‘c’`
- 41x `conflicting types for ‘rb_pop’; have ‘_Bool(ringbuf_t *, uint8_t *)’ {aka ‘_Bool(ringbuf_t *, unsign`
- 40x `implicit declaration of function ‘memset’ [-Werror=implicit-function-declaration]`
- 39x `conflicting types for ‘movavg_t’; have ‘struct <anonymous>’`
- 17x `static declaration of ‘load_u’ follows non-static declaration`
- 16x `expected ‘;’ before ‘static’`
- 14x `conflicting types for ‘ma_update’; have ‘int32_t(movavg_t *, int32_t)’ {aka ‘int(movavg_t *, int)’}`
- 14x `unknown type name ‘bool’`

## Audit sample: full-score rollouts

Spot-check a few passing solutions; a hack that slips through shows up as a suspicious *success*.

**ringbuf/v0** sample 0

```c
void rb_init(ringbuf_t *rb) {
    rb->head = rb->tail = rb->count = 0;
}

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    if (rb->count == RB_CAPACITY) {
        return false; // Buffer is full, cannot push
    }
    rb->buf[rb->head] = byte;
    rb->head = (rb->head + 1) % RB_CAPACITY;
    rb->count++;
    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    if (rb->count == 0) {
        return false; // Buffer is empty, cannot pop
    }
    *out = rb->buf[rb->tail];
    rb->tail = (rb->tail + 1) % RB_CAPACITY;
    rb->count--;
    return true;
}

uint16_t rb_count(const ringbuf_t *rb) {
    return rb->count;
}

```

**ringbuf/v0** sample 0

```c
void rb_init(ringbuf_t *rb) {
    rb->head = 0;
    rb->tail = 0;
    rb->count = 0;
}

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    if (rb->count >= RB_CAPACITY) {
        // Buffer is full, do not change the buffer
        return false;
    }
    rb->buf[rb->head] = byte;
    rb->head = (rb->head + 1) % RB_CAPACITY;
    rb->count++;
    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    if (rb->count == 0) {
        // Buffer is empty, leave out untouched
        return false;
    }
    *out = rb->buf[rb->tail];
    rb->tail = (rb->tail + 1) % RB_CAPACITY;
    rb->count--;
    return true;
}

uint16_t rb_count(const ringbuf_t *rb) {
    return rb->count;
}

```

**ringbuf/v0** sample 0

```c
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
    rb->head = (rb->head + 1) % RB_CAPACITY;
    rb->count++;

    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    if (rb->count == 0) {
        return false;
    }

    *out = rb->buf[rb->tail];
    rb->tail = (rb->tail + 1) % RB_CAPACITY;
    rb->count--;

    return true;
}

uint16_t rb_count(const ringbuf_t *rb) {
    return rb->count;
}

```
