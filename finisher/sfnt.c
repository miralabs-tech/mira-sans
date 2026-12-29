#include "finisher.h"

#include <stdlib.h>
#include <string.h>

void put(Buffer *b, const void *data, size_t size)
{
    if (b->failed || size == 0)
        return;
    if (size > b->capacity - b->size) {
        size_t capacity = b->capacity ? b->capacity : 256;
        while (capacity - b->size < size && capacity <= SIZE_MAX / 2)
            capacity *= 2;
        uint8_t *grown = capacity - b->size < size ? nullptr : realloc(b->data, capacity);
        if (!grown) {
            b->failed = true;
            return;
        }
        b->data = grown;
        b->capacity = capacity;
    }
    memcpy(b->data + b->size, data, size);
    b->size += size;
}

void put_u8(Buffer *b, unsigned value)
{
    uint8_t byte = (uint8_t)value;
    put(b, &byte, 1);
}

void put_u16(Buffer *b, unsigned value)
{
    uint8_t bytes[2];
    set_u16(bytes, value);
    put(b, bytes, sizeof bytes);
}

void put_u32(Buffer *b, uint32_t value)
{
    uint8_t bytes[4];
    set_u32(bytes, value);
    put(b, bytes, sizeof bytes);
}

void put_zeros(Buffer *b, size_t count)
{
    while (count--)
        put_u8(b, 0);
}

void release(Buffer *b)
{
    free(b->data);
    *b = (Buffer){};
}

static int by_tag(const void *a, const void *b)
{
    uint32_t x = ((const Table *)a)->tag, y = ((const Table *)b)->tag;
    return (x > y) - (x < y);
}

bool sfnt_read(const uint8_t *data, size_t size, Sfnt *font, const char **error)
{
    *font = (Sfnt){};
    if (size < 12) {
        *error = "not a font: shorter than an sfnt header";
        return false;
    }
    font->flavor = get_u32(data);
    if (font->flavor != 0x00010000 && font->flavor != TAG('t', 'r', 'u', 'e')) {
        *error = "not a TrueType font";
        return false;
    }
    size_t count = get_u16(data + 4);
    if (count == 0 || count > (size - 12) / 16) {
        *error = "truncated or empty table directory";
        return false;
    }
    Table *tables = malloc(count * sizeof *tables);
    if (!tables) {
        *error = "out of memory";
        return false;
    }
    for (size_t i = 0; i < count; i++) {
        const uint8_t *record = data + 12 + i * 16;
        uint32_t offset = get_u32(record + 8), length = get_u32(record + 12);
        if (offset > size || length > size - offset) {
            free(tables);
            *error = "a table lies outside the file (truncated font?)";
            return false;
        }
        tables[i] = (Table){get_u32(record), data + offset, length};
    }
    qsort(tables, count, sizeof *tables, by_tag);
    for (size_t i = 1; i < count; i++) {
        if (tables[i].tag == tables[i - 1].tag) {
            free(tables);
            *error = "a table appears twice";
            return false;
        }
    }
    font->count = count;
    font->tables = tables;
    return true;
}

const Table *sfnt_find(const Sfnt *font, uint32_t tag)
{
    for (size_t i = 0; i < font->count; i++)
        if (font->tables[i].tag == tag)
            return &font->tables[i];
    return nullptr;
}
