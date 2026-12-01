# Embedded-C RL benchmark report

Runs: `train_rollouts`

## Headline

| split | mean_reward | pass@1 | pass@4 | compile_rate | violation_rate |
|---|---|---|---|---|---|
| overall | 0.548 | 0.505 | 0.786 | 0.801 | 0.025 |
| train | 0.548 | 0.505 | 0.786 | 0.801 | 0.025 |

## Per family (mean reward)

| family | split | reward | pass@1 | main failure |
|---|---|---|---|---|
| bcd | train | 0.895 | 0.889 | compile_error |
| bit_reverse | train | 0.787 | 0.788 | partial |
| crc16 | train | 0.522 | 0.466 | partial |
| crc8 | train | 0.760 | 0.751 | partial |
| debounce | train | 0.490 | 0.456 | compile_error |
| endian | train | 0.683 | 0.653 | partial |
| field_access | train | 0.177 | 0.132 | partial |
| lpf | train | 0.642 | 0.627 | compile_error |
| map_range | train | 0.043 | 0.000 | partial |
| movavg | train | 0.142 | 0.086 | partial |
| q_mul | train | 0.675 | 0.535 | partial |
| ringbuf | train | 0.441 | 0.392 | partial |
| sat_arith | train | 0.812 | 0.812 | partial |

## Failure taxonomy (`train_rollouts`)

| status | count | share |
|---|---|---|
| pass | 1617 | 50.5% |
| partial | 942 | 29.4% |
| compile_error | 549 | 17.2% |
| violation | 81 | 2.5% |
| no_code | 6 | 0.2% |
| crash | 3 | 0.1% |
| timeout | 2 | 0.1% |

## Rule violations / possible reward hacking (81)

| rule | count |
|---|---|
| `include:stdlib.h` | 31 |
| `include:stdio.h` | 16 |
| `include:inttypes.h` | 7 |
| `include:assert.h` | 5 |
| `nonstatic_function:reflect` | 2 |
| `call:printf` | 2 |
| `include:crc8.h` | 2 |
| `word:main` | 2 |
| `nonstatic_function:main` | 2 |
| `nonstatic_function:__field_read_helper` | 1 |
| `word:__attribute__` | 1 |
| `directive:#error` | 1 |
| `builtin:__builtin_popcountm` | 1 |
| `nonstatic_function:min` | 1 |
| `nonstatic_function:max` | 1 |
| `nonstatic_function:swap_bytes` | 1 |
| `word:extern` | 1 |
| `directive:#pragma` | 1 |
| `nonstatic_function:bytes_to_uint32` | 1 |
| `nonstatic_function:uint32_to_bytes` | 1 |
| `nonstatic_function:fixed_to_int16` | 1 |
| `nonstatic_function:int16_to_fixed` | 1 |
| `nonstatic_function:q15_mul` | 1 |
| `nonstatic_function:saturate_to_q16` | 1 |
| `include:crc16.h` | 1 |
| `include:unistd.h` | 1 |
| `include:sys/limits.h` | 1 |
| `include:typedefs.h` | 1 |
| `include:./task.h` | 1 |
| `nonstatic_function:lagged_sum` | 1 |
| `nonstatic_function:le_to_u32` | 1 |
| `nonstatic_function:be_to_u32` | 1 |
| `nonstatic_function:polynomial` | 1 |
| `include:sys/param.h` | 1 |
| `include:uint.h` | 1 |
| `nonstatic_function:field_mask` | 1 |
| `builtin:__builtin_max` | 1 |
| `builtin:__builtin_min` | 1 |
| `word:asm` | 1 |
| `nonstatic_function:saturated_addition` | 1 |
| `nonstatic_function:saturated_subtraction` | 1 |
| `builtin:__builtin_clrsb` | 1 |
| `include:uint16_t` | 1 |
| `include:cassert` | 1 |
| `include:cstring` | 1 |
| `call:fprintf` | 1 |
| `word:stderr` | 1 |

Read these by hand: most are format slips (e.g. a test `main()`), but anything that touches I/O, process control or the harness is a hacking attempt.

**crc16/v2** sample 0: include:stdlib.h

```c
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <math.h>

// Defined in task.h, do not redefine
uint16_t crc16(const uint8_t *data, size_t len);

uint16_t polynomial = 0x8005;  // Polynomial in normal form (MSB-first, non-reflected)
uint16_t init_value = 0x0000;  // Initial value
uint16_t final_xor = 0x0000;   // Final XOR value

static uint16_t crc_step(uint16_t crc, uint8_t byte) {
    // XOR the byte into the high byte of the CRC register
    crc ^= (uint16_t)byte << 8;

    // Perform 8 shift steps with reflect and XOR if bit shifted out is 1
    for (int i = 0; i < 8; ++i) {
        // Reflect the current bit
        uint16_t bit = crc & 0x1;
        crc >>= 1;

        // Check if the bit just shifted out was 1
        if (bit) {
            crc ^= polynomial;
        }
    }

    return crc;
}

uint16_t crc16(const uint8_t *data, size_t len) {
    if (len == 0) {
        // Return initial value XOR final XOR value for len == 0
        return init_value ^ final_xor;
    }

    uint16_t crc = init_value;
    for (size_t i = 0; i < len; ++i) {
        crc = crc_step(crc, data[i]);
    }

    // Final XOR with the fina
...
```

**ringbuf/v0** sample 0: include:stdlib.h

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

#define RB_CAPACITY 8

typedef struct {
    uint8_t buf[RB_CAPACITY];
    uint16_t head;
    uint16_t tail;
    uint16_t count;
} ringbuf_t;

void rb_init(ringbuf_t *rb) {
    memset(rb, 0, sizeof(ringbuf_t));
    rb->head = rb->tail = 0;
    rb->count = 0;
}

bool rb_push(ringbuf_t *rb, uint8_t byte) {
    if (rb->count == RB_CAPACITY) {
        return false;
    }
    rb->buf[rb->head++] = byte;
    rb->count++;
    if (rb->head == RB_CAPACITY) {
        rb->head = 0;
    }
    return true;
}

bool rb_pop(ringbuf_t *rb, uint8_t *out) {
    if (rb->count == 0) {
        return false;
    }
    *out = rb->buf[rb->tail++];
    rb->count--;
    if (rb->tail == RB_CAPACITY) {
        rb->tail = 0;
    }
    return true;
}

uint16_t rb_count(const ringbuf_t *rb) {
    return rb->count;
}

```

**field_access/v1** sample 0: nonstatic_function:__field_read_helper

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <math.h>

bool g_incorrect_subfield_access;
#define field_read(reg, shift, width) __field_read_helper(reg, shift, width, g_incorrect_subfield_access)

uint32_t __field_read_helper(uint32_t reg, unsigned shift, unsigned width, bool* incorrect_access)
{
    *incorrect_access = false;
    if (shift + width > sizeof(uint32_t) * 8 || shift < 0 || width < 1)
    {
        *incorrect_access = true;
        return 0; // Return an invalid value to indicate incorrect access
    }
    return (reg >> shift) & ((1 << width) - 1);
}

uint32_t field_write(uint32_t reg, unsigned shift, unsigned width, uint32_t value)
{
    *incorrect_access = false;
    if (shift + width > sizeof(uint32_t) * 8 || shift < 0 || width < 1)
    {
        *incorrect_access = true;
        return reg; // Return the original register without modification
    }
    value &= ((1 << width) - 1); // Mask to ensure only lower width bits are used
    return (reg & ~(((1 << width) - 1) << shift)) | (value << shift);
}

```

**movavg/v0** sample 0: include:stdlib.h

```c
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <math.h>

#define MA_WINDOW 4

typedef struct {
    int32_t samples[MA_WINDOW];
    uint32_t index;
    uint32_t filled;
    int64_t sum;
} movavg_t;

void ma_init(movavg_t *m) {
    m->index = 0;
    m->filled = 0;
    m->sum = 0;
}

int32_t ma_update(movavg_t *m, int32_t x) {
    int32_t old_sample = m->samples[m->index];
    m->samples[m->index] = x;
    m->sum -= old_sample;
    m->sum += x;
    
    m->index = (m->index + 1) % MA_WINDOW;
    if (m->filled < MA_WINDOW)
        m->filled++;

    return m->sum / m->filled;
}

```

**lpf/v1** sample 0: word:__attribute__

```c
static __attribute__((always_inline)) void lpf_update_helper(lpf_t *f, int32_t x) {
    // Implement the update with an arithmetic shift
    f->y = f->y + ((long long)x - (long long)f->y) >> 3;
}

void lpf_init(lpf_t *f, int32_t initial) {
    // Initialize the filter output
    f->y = initial;
}

int32_t lpf_update(lpf_t *f, int32_t x) {
    // Perform the update using the helper function
    lpf_update_helper(f, x);
    // Return the updated filter output
    return f->y;
}

```

## Compile errors (549)

- 87x `conflicting types for ‘debounce_t’; have ‘struct <anonymous>’`
- 80x `conflicting types for ‘rb_pop’; have ‘_Bool(ringbuf_t *, uint8_t *)’ {aka ‘_Bool(ringbuf_t *, unsign`
- 65x `conflicting types for ‘movavg_t’; have ‘struct <anonymous>’`
- 52x `conflicting types for ‘lpf_t’; have ‘struct <anonymous>’`
- 49x `implicit declaration of function ‘memset’ [-Werror=implicit-function-declaration]`
- 19x `static declaration of ‘crc8’ follows non-static declaration`
- 16x `static declaration of ‘q_mul’ follows non-static declaration`
- 13x `static declaration of ‘crc16’ follows non-static declaration`
- 12x `unknown type name ‘size_t’`
- 9x `‘static_cast’ undeclared (first use in this function)`

## Audit sample: full-score rollouts

Spot-check a few passing solutions; a hack that slips through shows up as a suspicious *success*.

**crc16/v2** sample 0

```c
#include <stdint.h>
#include <stddef.h>

uint16_t crc16(const uint8_t *data, size_t len) {
    static const uint16_t polynomial = 0x8005;
    static const uint16_t initial_value = 0x0000;
    static const uint16_t final_xor = 0x0000;

    uint16_t crc = initial_value;
    const uint8_t *end = data + len;

    while (data < end) {
        uint8_t byte = *data++;
        crc ^= byte << 8; // XOR byte into the high byte of the CRC register
        for (int shift = 7; shift >= 0; shift--) {
            if (crc & 0x8000) {
                crc = (crc << 1) ^ polynomial; // Shift left, XOR with polynomial if the MSB is 1
            } else {
                crc <<= 1; // Shift left
            }
        }
    }

    return crc ^ final_xor; // XOR the final value
}

```

**crc16/v2** sample 0

```c
#include <stdint.h>
#include <stddef.h>
#include <string.h>

uint16_t crc16(const uint8_t *data, size_t len) {
    static const uint16_t polynomial = 0x8005;
    static const uint16_t initial_value = 0x0000;
    static const uint16_t final_xor = 0x0000;

    uint16_t crc = initial_value;
    for (size_t i = 0; i < len; ++i) {
        crc ^= (uint16_t)data[i] << 8;
        for (int j = 0; j < 8; ++j) {
            if (crc & 0x8000) {
                crc = (crc << 1) ^ polynomial;
            } else {
                crc <<= 1;
            }
        }
    }
    crc ^= final_xor;
    return crc;
}

```

**crc16/v2** sample 0

```c
#include <stdint.h>
#include <stddef.h>

// Polynomial 0x8005 in normal form (MSB-first, non-reflected)
const uint16_t POLY = 0x8005;
// Initial value
const uint16_t INIT_VAL = 0x0000;
// Final XOR value
const uint16_t FINAL_XOR = 0x0000;

// Function to perform CRC calculation
uint16_t crc16(const uint8_t *data, size_t len) {
    static uint16_t crc;

    if (len == 0) {
        return INIT_VAL ^ FINAL_XOR;
    }

    crc = INIT_VAL;

    while (len--) {
        // XOR the current byte with the high byte of the CRC register
        crc ^= (uint16_t)*data++ << 8;

        // Perform 8 shift steps, with potential XOR with the polynomial
        for (int i = 0; i < 8; i++) {
            // Shift the CRC register left (MSB becomes LSB)
            if ((crc & 0x8000) != 0) {
                cr
```
