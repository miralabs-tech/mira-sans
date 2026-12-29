#ifndef FINISHER_H
#define FINISHER_H

#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint8_t *data;
    size_t size;
    size_t capacity;
    bool failed;
} Buffer;

void put(Buffer *b, const void *data, size_t size);
void put_u8(Buffer *b, unsigned value);
void put_u16(Buffer *b, unsigned value);
void put_u32(Buffer *b, uint32_t value);
void put_zeros(Buffer *b, size_t count);
void release(Buffer *b);

static inline uint16_t get_u16(const uint8_t *p)
{
    return (uint16_t)(p[0] << 8 | p[1]);
}

static inline int16_t get_i16(const uint8_t *p)
{
    int value = get_u16(p);
    return (int16_t)(value >= 0x8000 ? value - 0x10000 : value);
}

static inline uint32_t get_u32(const uint8_t *p)
{
    return (uint32_t)get_u16(p) << 16 | get_u16(p + 2);
}

static inline void set_u16(uint8_t *p, unsigned value)
{
    p[0] = (uint8_t)(value >> 8);
    p[1] = (uint8_t)value;
}

static inline void set_u32(uint8_t *p, uint32_t value)
{
    set_u16(p, value >> 16);
    set_u16(p + 2, value & 0xFFFF);
}

static inline size_t pad4(size_t size)
{
    return (size + 3) & ~(size_t)3;
}

#define TAG(a, b, c, d) ((uint32_t)(a) << 24 | (uint32_t)(b) << 16 | (uint32_t)(c) << 8 | (uint32_t)(d))

typedef struct {
    uint32_t tag;
    const uint8_t *data;
    uint32_t length;
} Table;

typedef struct {
    uint32_t flavor;
    size_t count;
    Table *tables;
} Sfnt;

/* Tables come back sorted by tag and point into `data`. Release with free(font->tables). */
bool sfnt_read(const uint8_t *data, size_t size, Sfnt *font, const char **error);
const Table *sfnt_find(const Sfnt *font, uint32_t tag);

/* Writes to `control` the moves, in the hinter's own language, that put the operators back where they are drawn. */
bool level(const uint8_t *hinted, size_t size, unsigned first_ppem, unsigned last_ppem, Buffer *control, const char **error);
bool hint(const uint8_t *data, size_t size, Buffer *out, const char **error);
bool woff2_encode(const uint8_t *ttf, size_t size, bool name_last, Buffer *out, const char **error);

#endif
