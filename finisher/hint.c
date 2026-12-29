#include "finisher.h"

#include <ttfautohint.h>

#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

constexpr unsigned HINTING_RANGE_MIN = 8;
constexpr unsigned HINTING_RANGE_MAX = 48;

/* Same edit of the version string as ttfautohint's own command line makes, which the library leaves to its caller. */
static int add_version(unsigned short platform, unsigned short encoding, unsigned short language, unsigned short name_id,
                       unsigned short *length, unsigned char **text, void *data)
{
    (void)language;
    (void)data;
    if (name_id != 5)
        return 0;

    static const char info[] = "; ttfautohint (v" TTFAUTOHINT_VERSION ")";
    static const char marker[] = "; ttfautohint";
    size_t unit = platform == 1 || (platform == 3 && encoding != 1 && encoding != 10) ? 1 : 2;

    unsigned char added[2 * sizeof info] = {};
    unsigned char old[2 * sizeof marker] = {};
    size_t added_length = unit * (sizeof info - 1), old_length = unit * (sizeof marker - 1);
    for (size_t i = 0; i < sizeof info - 1; i++)
        added[i * unit + unit - 1] = (unsigned char)info[i];
    for (size_t i = 0; i < sizeof marker - 1; i++)
        old[i * unit + unit - 1] = (unsigned char)marker[i];

    for (size_t at = 0; at + old_length <= *length; at++) {
        if (memcmp(*text + at, old, old_length) != 0)
            continue;
        size_t end = at + 2 * unit;
        for (; end < *length; end++) {
            if ((*text)[end] == ';' && (unit == 1 || (*text)[end - 1] == 0)) {
                end -= unit - 1;
                break;
            }
        }
        memmove(*text + at, *text + end, *length - end);
        *length = (unsigned short)(*length - (end - at));
        break;
    }

    if (*length > 0xFFFF - added_length)
        return 0;
    unsigned char *grown = realloc(*text, *length + added_length);
    if (!grown)
        return 1;
    memcpy(grown + *length, added, added_length);
    *text = grown;
    *length = (unsigned short)(*length + added_length);
    return 0;
}

static unsigned long long source_date_epoch(void)
{
    const char *text = getenv("SOURCE_DATE_EPOCH");
    if (!text)
        return ULLONG_MAX;
    char *end;
    unsigned long long epoch = strtoull(text, &end, 10);
    if (end == text || *end != '\0' || epoch > 0xFFFFFFFFu) {
        fprintf(stderr, "finish: SOURCE_DATE_EPOCH ignored: not a number of seconds: %s\n", text);
        return ULLONG_MAX;
    }
    return epoch;
}

static bool autohint(const uint8_t *data, size_t size, const Buffer *control, Buffer *out, const char **error)
{
    static char message[256];
    char *hinted = nullptr;
    size_t hinted_size = 0;
    const unsigned char *text = nullptr;

    TA_Error code = TTF_autohint("in-buffer, in-buffer-len, out-buffer, out-buffer-len,"
                                 "hinting-range-min, hinting-range-max, info-callback, error-string, epoch,"
                                 "control-buffer, control-buffer-len",
                                 (const char *)data, size, &hinted, &hinted_size,
                                 HINTING_RANGE_MIN, HINTING_RANGE_MAX, add_version, &text, source_date_epoch(),
                                 (const char *)control->data, control->size);
    if (code) {
        snprintf(message, sizeof message, "ttfautohint error 0x%02X: %s", (unsigned)code,
                 text ? (const char *)text : "unknown error");
        *error = message;
        return false;
    }
    *out = (Buffer){.data = (uint8_t *)hinted, .size = hinted_size, .capacity = hinted_size};
    return true;
}

bool hint(const uint8_t *data, size_t size, Buffer *out, const char **error)
{
    Buffer first = {}, control = {};
    bool ok = autohint(data, size, &control, &first, error)
              && level(first.data, first.size, HINTING_RANGE_MIN, HINTING_RANGE_MAX, &control, error)
              && autohint(data, size, &control, out, error);
    release(&first);
    release(&control);
    return ok;
}
