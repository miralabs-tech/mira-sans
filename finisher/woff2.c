#include "finisher.h"

#include <brotli/encode.h>

#include <stdlib.h>
#include <string.h>

static const char KNOWN_TAGS[] =
    "cmapheadhheahmtxmaxpnameOS/2postcvt fpgmglyflocaprepCFF VORGEBDTEBLCgasphdmxkernLTSHPCLTVDMXvheavmtxBASE"
    "GDEFGPOSGSUBEBSCJSTFMATHCBDTCBLCCOLRCPALSVG sbixacntavarbdatblocbslncvarfdscfeatfmtxfvargvarhstyjustlcar"
    "mortmorxopbdproptrakZapfSilfGlatGlocFeatSill";
static_assert(sizeof KNOWN_TAGS == 63 * 4 + 1);

constexpr unsigned ARBITRARY_TAG = 63;
constexpr size_t HEADER_SIZE = 48;

typedef struct {
    uint32_t tag;
    const uint8_t *data;
    size_t length;
    const uint8_t *stream;
    size_t stream_length;
    unsigned version;
    bool transformed;
    uint32_t checksum;
} Entry;

typedef struct {
    Buffer contours, points, flags, glyphs, composites, boxes, instructions;
    uint8_t *box_bitmap, *overlap_bitmap;
    bool overlaps;
} Streams;

static void put_255(Buffer *b, unsigned value)
{
    if (value < 253) {
        put_u8(b, value);
    } else if (value < 506) {
        put_u8(b, 255);
        put_u8(b, value - 253);
    } else if (value < 762) {
        put_u8(b, 254);
        put_u8(b, value - 506);
    } else {
        put_u8(b, 253);
        put_u16(b, value);
    }
}

static void put_base128(Buffer *b, uint32_t value)
{
    int shift = 28;
    while (shift > 0 && value >> shift == 0)
        shift -= 7;
    for (; shift > 0; shift -= 7)
        put_u8(b, 0x80 | (value >> shift & 0x7F));
    put_u8(b, value & 0x7F);
}

static void put_triplet(Streams *s, bool on_curve, int x, int y)
{
    unsigned ax = (unsigned)abs(x), ay = (unsigned)abs(y);
    unsigned base = on_curve ? 0 : 128;
    unsigned xs = x >= 0, ys = y >= 0, signs = xs + 2 * ys;

    if (x == 0 && ay < 1280) {
        put_u8(&s->flags, base + ((ay & 0xF00) >> 7) + ys);
        put_u8(&s->glyphs, ay & 0xFF);
    } else if (y == 0 && ax < 1280) {
        put_u8(&s->flags, base + 10 + ((ax & 0xF00) >> 7) + xs);
        put_u8(&s->glyphs, ax & 0xFF);
    } else if (ax > 0 && ay > 0 && ax < 65 && ay < 65) {
        put_u8(&s->flags, base + 20 + ((ax - 1) & 0x30) + (((ay - 1) & 0x30) >> 2) + signs);
        put_u8(&s->glyphs, ((ax - 1) & 0xF) << 4 | ((ay - 1) & 0xF));
    } else if (ax > 0 && ay > 0 && ax < 769 && ay < 769) {
        put_u8(&s->flags, base + 84 + 12 * (((ax - 1) & 0x300) >> 8) + (((ay - 1) & 0x300) >> 6) + signs);
        put_u8(&s->glyphs, (ax - 1) & 0xFF);
        put_u8(&s->glyphs, (ay - 1) & 0xFF);
    } else if (ax < 4096 && ay < 4096) {
        put_u8(&s->flags, base + 120 + signs);
        put_u8(&s->glyphs, ax >> 4);
        put_u8(&s->glyphs, (ax & 0xF) << 4 | ay >> 8);
        put_u8(&s->glyphs, ay & 0xFF);
    } else {
        put_u8(&s->flags, base + 124 + signs);
        put_u16(&s->glyphs, ax);
        put_u16(&s->glyphs, ay);
    }
}

static void mark(uint8_t *bitmap, size_t id)
{
    bitmap[id >> 3] |= (uint8_t)(0x80 >> (id & 7));
}

/* Reads one axis of a simple glyph: `brief` and `same` are the two flag bits of that axis. */
static bool read_deltas(const uint8_t *g, size_t size, size_t *at, const uint8_t *flags, size_t count,
                        unsigned brief, unsigned same, int *deltas)
{
    for (size_t i = 0; i < count; i++) {
        if (flags[i] & brief) {
            if (size - *at < 1)
                return false;
            int value = g[(*at)++];
            deltas[i] = flags[i] & same ? value : -value;
        } else if (flags[i] & same) {
            deltas[i] = 0;
        } else {
            if (size - *at < 2)
                return false;
            deltas[i] = get_i16(g + *at);
            *at += 2;
        }
    }
    return true;
}

static bool encode_simple(Streams *s, size_t id, const uint8_t *g, size_t size, size_t contours, const char **error)
{
    *error = "malformed simple glyph";
    size_t at = 10;
    if (contours > (size - at) / 2)
        return false;
    long previous = -1;
    for (size_t i = 0; i < contours; i++, at += 2) {
        long end = get_u16(g + at);
        if (end <= previous)
            return false;
        put_255(&s->points, (unsigned)(end - previous));
        previous = end;
    }
    size_t count = (size_t)previous + 1;

    if (size - at < 2)
        return false;
    size_t instructions = get_u16(g + at);
    at += 2;
    if (instructions > size - at)
        return false;
    const uint8_t *program = g + at;
    at += instructions;

    uint8_t *flags = malloc(count);
    int *x = malloc(count * sizeof *x), *y = malloc(count * sizeof *y);
    bool ok = false;
    if (!flags || !x || !y) {
        *error = "out of memory";
        goto done;
    }
    for (size_t i = 0; i < count;) {
        if (at >= size)
            goto done;
        uint8_t flag = g[at++];
        if (flag & 0x80) {
            *error = "cubic outlines are not supported";
            goto done;
        }
        size_t times = 1;
        if (flag & 0x08) {
            if (at >= size)
                goto done;
            times += g[at++];
        }
        if (times > count - i)
            goto done;
        while (times--)
            flags[i++] = flag;
    }
    if (!read_deltas(g, size, &at, flags, count, 0x02, 0x10, x) || !read_deltas(g, size, &at, flags, count, 0x04, 0x20, y))
        goto done;

    long long px = 0, py = 0, x_min = 0, y_min = 0, x_max = 0, y_max = 0;
    for (size_t i = 0; i < count; i++) {
        px += x[i];
        py += y[i];
        if (i == 0 || px < x_min)
            x_min = px;
        if (i == 0 || py < y_min)
            y_min = py;
        if (i == 0 || px > x_max)
            x_max = px;
        if (i == 0 || py > y_max)
            y_max = py;
        put_triplet(s, flags[i] & 0x01, x[i], y[i]);
    }
    put_255(&s->glyphs, (unsigned)instructions);
    put(&s->instructions, program, instructions);

    if (flags[0] & 0x40) {
        mark(s->overlap_bitmap, id);
        s->overlaps = true;
    }
    if (x_min != get_i16(g + 2) || y_min != get_i16(g + 4) || x_max != get_i16(g + 6) || y_max != get_i16(g + 8)) {
        mark(s->box_bitmap, id);
        put(&s->boxes, g + 2, 8);
    }
    ok = true;
done:
    free(flags);
    free(x);
    free(y);
    return ok;
}

static bool encode_composite(Streams *s, size_t id, const uint8_t *g, size_t size, const char **error)
{
    *error = "malformed composite glyph";
    size_t at = 10;
    unsigned flags, program = 0;
    do {
        if (size - at < 4)
            return false;
        flags = get_u16(g + at);
        size_t length = 4 + (flags & 0x0001 ? 4 : 2) + (flags & 0x0008 ? 2 : flags & 0x0040 ? 4 : flags & 0x0080 ? 8 : 0);
        if (length > size - at)
            return false;
        put(&s->composites, g + at, length);
        at += length;
        program |= flags & 0x0100;
    } while (flags & 0x0020);

    if (program) {
        if (size - at < 2)
            return false;
        size_t instructions = get_u16(g + at);
        at += 2;
        if (instructions > size - at)
            return false;
        put_255(&s->glyphs, (unsigned)instructions);
        put(&s->instructions, g + at, instructions);
    }
    mark(s->box_bitmap, id);
    put(&s->boxes, g + 2, 8);
    return true;
}

static bool encode_glyph(Streams *s, size_t id, const uint8_t *g, size_t size, const char **error)
{
    if (size != 0 && size < 10) {
        *error = "glyph shorter than its header";
        return false;
    }
    int contours = size ? get_i16(g) : 0;
    put_u16(&s->contours, (unsigned)contours & 0xFFFF);
    if (contours > 0)
        return encode_simple(s, id, g, size, (size_t)contours, error);
    if (contours == -1)
        return encode_composite(s, id, g, size, error);
    if (contours < 0) {
        *error = "unknown kind of glyph";
        return false;
    }
    return true;
}

/* Pads each glyph to four bytes as fontTools does, then transforms; `x_min` serves the hmtx transform. */
static bool encode_glyphs(const Table *glyf, const Table *loca, size_t count, unsigned format, Buffer *padded,
                          Buffer *offsets, unsigned *new_format, Buffer *transformed, int16_t *x_min, const char **error)
{
    size_t width = format ? 4 : 2;
    if (loca->length / width < count + 1) {
        *error = "loca table too short";
        return false;
    }
    Streams s = {};
    size_t box_bitmap_size = 4 * ((count + 31) / 32), overlap_size = (count + 7) / 8;
    s.box_bitmap = calloc(box_bitmap_size + 1, 1);
    s.overlap_bitmap = calloc(overlap_size + 1, 1);
    uint32_t *starts = malloc((count + 1) * sizeof *starts);
    bool ok = false;
    if (!s.box_bitmap || !s.overlap_bitmap || !starts) {
        *error = "out of memory";
        goto done;
    }

    size_t previous = 0;
    for (size_t i = 0; i <= count; i++) {
        size_t offset = format ? get_u32(loca->data + i * 4) : (size_t)get_u16(loca->data + i * 2) * 2;
        if (offset < previous || offset > glyf->length) {
            *error = "loca points outside glyf";
            goto done;
        }
        if (i > 0) {
            const uint8_t *g = glyf->data + previous;
            size_t size = offset - previous;
            if (!encode_glyph(&s, i - 1, g, size, error))
                goto done;
            x_min[i - 1] = size && get_i16(g) != 0 ? get_i16(g + 2) : 0;
            starts[i - 1] = (uint32_t)padded->size;
            put(padded, g, size);
            put_zeros(padded, pad4(size) - size);
        }
        previous = offset;
    }
    starts[count] = (uint32_t)padded->size;
    *new_format = padded->size < 0x20000 ? 0 : 1;
    for (size_t i = 0; i <= count; i++) {
        if (*new_format)
            put_u32(offsets, starts[i]);
        else
            put_u16(offsets, starts[i] / 2);
    }

    const Buffer *streams[] = {&s.contours, &s.points, &s.flags, &s.glyphs, &s.composites, &s.boxes, &s.instructions};
    put_u16(transformed, 0);
    put_u16(transformed, s.overlaps);
    put_u16(transformed, (unsigned)count);
    put_u16(transformed, *new_format);
    for (size_t i = 0; i < 7; i++)
        put_u32(transformed, (uint32_t)(streams[i]->size + (streams[i] == &s.boxes ? box_bitmap_size : 0)));
    for (size_t i = 0; i < 7; i++) {
        if (streams[i] == &s.boxes)
            put(transformed, s.box_bitmap, box_bitmap_size);
        put(transformed, streams[i]->data, streams[i]->size);
    }
    if (s.overlaps)
        put(transformed, s.overlap_bitmap, overlap_size);

    ok = !padded->failed && !offsets->failed && !transformed->failed;
    for (size_t i = 0; i < 7; i++)
        ok = ok && !streams[i]->failed;
    if (!ok)
        *error = "out of memory";
done:
    release(&s.contours);
    release(&s.points);
    release(&s.flags);
    release(&s.glyphs);
    release(&s.composites);
    release(&s.boxes);
    release(&s.instructions);
    free(s.box_bitmap);
    free(s.overlap_bitmap);
    free(starts);
    return ok;
}

/* Leaves `out` empty when the transform does not apply. */
static void encode_hmtx(const Table *hhea, const Table *hmtx, size_t glyphs, const int16_t *x_min, Buffer *out)
{
    if (!hhea || !hmtx || hhea->length < 36)
        return;
    size_t metrics = get_u16(hhea->data + 34);
    if (metrics == 0 || metrics > glyphs || hmtx->length != 2 * glyphs + 2 * metrics)
        return;

    bool proportional = false, monospaced = false;
    for (size_t i = 0; i < metrics; i++)
        proportional = proportional || get_i16(hmtx->data + 4 * i + 2) != x_min[i];
    for (size_t i = metrics; i < glyphs; i++)
        monospaced = monospaced || get_i16(hmtx->data + 4 * metrics + 2 * (i - metrics)) != x_min[i];
    if (proportional && monospaced)
        return;

    put_u8(out, (proportional ? 0 : 1) | (monospaced ? 0 : 2));
    for (size_t i = 0; i < metrics; i++)
        put(out, hmtx->data + 4 * i, 2);
    if (proportional)
        for (size_t i = 0; i < metrics; i++)
            put(out, hmtx->data + 4 * i + 2, 2);
    if (monospaced)
        put(out, hmtx->data + 4 * metrics, 2 * (glyphs - metrics));
}

static uint32_t checksum(const uint8_t *data, size_t size)
{
    uint32_t sum = 0;
    for (size_t i = 0; i < size; i++)
        sum += (uint32_t)data[i] << (24 - 8 * (i & 3));
    return sum;
}

/* The checkSumAdjustment of the font a decoder rebuilds: tables in tag order, each padded to four bytes. */
static uint32_t adjustment(uint32_t flavor, Entry *entries, size_t count, size_t *total)
{
    unsigned selector = 0;
    while (2u << selector <= count)
        selector++;
    unsigned range = 16u << selector;
    uint8_t header[12];
    set_u32(header, flavor);
    set_u16(header + 4, (unsigned)count);
    set_u16(header + 6, range);
    set_u16(header + 8, selector);
    set_u16(header + 10, (unsigned)(count * 16 - range));

    uint32_t sum = checksum(header, sizeof header);
    size_t offset = sizeof header + 16 * count;
    for (size_t i = 0; i < count; i++) {
        entries[i].checksum = checksum(entries[i].data, entries[i].length);
        sum += entries[i].checksum * 2 + entries[i].tag + (uint32_t)offset + (uint32_t)entries[i].length;
        offset += pad4(entries[i].length);
    }
    *total = offset;
    return 0xB1B0AFBA - sum;
}

/* Appends one Brotli stream; BROTLI_OPERATION_FLUSH leaves it open and byte-aligned. */
static bool compress(const Buffer *in, BrotliEncoderOperation operation, Buffer *out)
{
    BrotliEncoderState *state = BrotliEncoderCreateInstance(nullptr, nullptr, nullptr);
    if (!state)
        return false;
    bool ok = BrotliEncoderSetParameter(state, BROTLI_PARAM_MODE, BROTLI_MODE_FONT)
        && BrotliEncoderSetParameter(state, BROTLI_PARAM_QUALITY, BROTLI_MAX_QUALITY);
    const uint8_t *next = in->data;
    size_t available = in->size;
    while (ok) {
        size_t space = 0;
        ok = BrotliEncoderCompressStream(state, operation, &available, &next, &space, nullptr, nullptr);
        size_t size = 0;
        const uint8_t *chunk = BrotliEncoderTakeOutput(state, &size);
        put(out, chunk, size);
        if (available == 0 && !BrotliEncoderHasMoreOutput(state)
            && (operation != BROTLI_OPERATION_FINISH || BrotliEncoderIsFinished(state)))
            break;
    }
    BrotliEncoderDestroyInstance(state);
    return ok && !out->failed;
}

static void put_entry(Buffer *directory, const Entry *e)
{
    unsigned index = 0;
    while (index < ARBITRARY_TAG && get_u32((const uint8_t *)KNOWN_TAGS + 4 * index) != e->tag)
        index++;
    put_u8(directory, index | e->version << 6);
    if (index == ARBITRARY_TAG)
        put_u32(directory, e->tag);
    put_base128(directory, (uint32_t)e->length);
    if (e->transformed)
        put_base128(directory, (uint32_t)e->stream_length);
}

bool woff2_encode(const uint8_t *ttf, size_t size, bool name_last, Buffer *out, const char **error)
{
    Sfnt font = {};
    if (!sfnt_read(ttf, size, &font, error))
        return false;

    Entry *entries = nullptr;
    int16_t *x_min = nullptr;
    uint8_t *new_head = nullptr;
    Buffer glyf_padded = {}, loca_padded = {}, glyf_stream = {}, hmtx_stream = {};
    Buffer stream = {}, compressed = {}, directory = {};
    bool ok = false;

    const Table *head = sfnt_find(&font, TAG('h', 'e', 'a', 'd'));
    const Table *maxp = sfnt_find(&font, TAG('m', 'a', 'x', 'p'));
    const Table *glyf = sfnt_find(&font, TAG('g', 'l', 'y', 'f'));
    const Table *loca = sfnt_find(&font, TAG('l', 'o', 'c', 'a'));
    if (!head || head->length < 54 || !maxp || maxp->length < 6 || !glyf || !loca) {
        *error = "head, maxp, glyf or loca is missing or too short";
        goto done;
    }
    size_t glyphs = get_u16(maxp->data + 4);
    unsigned format = get_u16(head->data + 50);
    if (format > 1) {
        *error = "unknown loca format";
        goto done;
    }

    entries = calloc(font.count, sizeof *entries);
    x_min = calloc(glyphs + 1, sizeof *x_min);
    new_head = malloc(head->length);
    if (!entries || !x_min || !new_head) {
        *error = "out of memory";
        goto done;
    }
    unsigned new_format = 0;
    if (!encode_glyphs(glyf, loca, glyphs, format, &glyf_padded, &loca_padded, &new_format, &glyf_stream, x_min, error))
        goto done;
    encode_hmtx(sfnt_find(&font, TAG('h', 'h', 'e', 'a')), sfnt_find(&font, TAG('h', 'm', 't', 'x')), glyphs, x_min,
                &hmtx_stream);

    memcpy(new_head, head->data, head->length);
    set_u32(new_head + 8, 0);
    set_u16(new_head + 16, get_u16(new_head + 16) | 1u << 11);
    set_u16(new_head + 50, new_format);

    size_t count = 0;
    for (size_t i = 0; i < font.count; i++) {
        const Table *t = &font.tables[i];
        if (t->tag == TAG('D', 'S', 'I', 'G'))
            continue;
        Entry e = {.tag = t->tag, .data = t->data, .length = t->length, .stream = t->data, .stream_length = t->length};
        if (t == head) {
            e.data = e.stream = new_head;
        } else if (t == glyf) {
            e.data = glyf_padded.data;
            e.length = glyf_padded.size;
            e.stream = glyf_stream.data;
            e.stream_length = glyf_stream.size;
            e.transformed = true;
        } else if (t == loca) {
            e.data = loca_padded.data;
            e.length = loca_padded.size;
            e.stream_length = 0;
            e.transformed = true;
        } else if (t->tag == TAG('h', 'm', 't', 'x') && hmtx_stream.size) {
            e.stream = hmtx_stream.data;
            e.stream_length = hmtx_stream.size;
            e.transformed = true;
            e.version = 1;
        }
        entries[count++] = e;
    }

    size_t total = 0;
    uint32_t adjust = adjustment(font.flavor, entries, count, &total);
    set_u32(new_head + 8, adjust);

    if (name_last) {
        size_t i = 0;
        while (i < count && entries[i].tag != TAG('n', 'a', 'm', 'e'))
            i++;
        if (i == count || entries[i].length == 0 || entries[i].length > 0x10000) {
            *error = "--name-last needs a name table of 1 to 65536 bytes";
            goto done;
        }
        Entry name = entries[i];
        memmove(entries + i, entries + i + 1, (count - i - 1) * sizeof *entries);
        entries[count - 1] = name;
    }

    for (size_t i = 0; i < count; i++) {
        put_entry(&directory, &entries[i]);
        if (i < count - (name_last ? 1 : 0))
            put(&stream, entries[i].stream, entries[i].stream_length);
    }
    if (stream.failed || hmtx_stream.failed
        || !compress(&stream, name_last ? BROTLI_OPERATION_FLUSH : BROTLI_OPERATION_FINISH, &compressed)) {
        *error = "Brotli compression failed";
        goto done;
    }
    if (name_last) {
        const Entry *name = &entries[count - 1];
        uint32_t block = (uint32_t)(name->stream_length - 1) << 3 | 1u << 19;
        put_u8(&compressed, block & 0xFF);
        put_u8(&compressed, block >> 8 & 0xFF);
        put_u8(&compressed, block >> 16);
        put(&compressed, name->stream, name->stream_length);
        put_u8(&compressed, 0x03);
    }

    size_t length = pad4(HEADER_SIZE + directory.size + compressed.size);
    put_u32(out, TAG('w', 'O', 'F', '2'));
    put_u32(out, font.flavor);
    put_u32(out, (uint32_t)length);
    put_u16(out, (unsigned)count);
    put_u16(out, 0);
    put_u32(out, (uint32_t)total);
    put_u32(out, (uint32_t)compressed.size);
    put(out, head->data + 4, 4);
    put_zeros(out, HEADER_SIZE - out->size);
    put(out, directory.data, directory.size);
    put(out, compressed.data, compressed.size);
    put_zeros(out, length - out->size);

    ok = !out->failed && !directory.failed && !compressed.failed;
    if (!ok)
        *error = "out of memory";
done:
    free(entries);
    free(x_min);
    free(new_head);
    free(font.tables);
    release(&glyf_padded);
    release(&loca_padded);
    release(&glyf_stream);
    release(&hmtx_stream);
    release(&stream);
    release(&compressed);
    release(&directory);
    return ok;
}
