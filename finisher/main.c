#include "finisher.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int fail(const char *what, const char *why)
{
    fprintf(stderr, "finish: %s: %s\n", what, why);
    return 1;
}

static bool read_file(const char *path, Buffer *out)
{
    FILE *file = fopen(path, "rb");
    if (!file)
        return false;
    uint8_t chunk[1 << 16];
    size_t got;
    while ((got = fread(chunk, 1, sizeof chunk, file)) > 0)
        put(out, chunk, got);
    bool ok = !ferror(file);
    if (out->failed) {
        errno = ENOMEM;
        ok = false;
    }
    return fclose(file) == 0 && ok;
}

static bool write_file(const char *stem, const char *extension, const Buffer *content)
{
    size_t length = strlen(stem) + strlen(extension) + 1;
    char *path = malloc(length);
    if (!path) {
        fail(stem, "out of memory");
        return false;
    }
    snprintf(path, length, "%s%s", stem, extension);
    FILE *file = fopen(path, "wb");
    bool ok = file != nullptr;
    if (file) {
        ok = fwrite(content->data, 1, content->size, file) == content->size;
        ok = fclose(file) == 0 && ok;
    }
    if (!ok)
        fail(path, strerror(errno));
    free(path);
    return ok;
}

int main(int argc, char **argv)
{
    const char *paths[2];
    int count = 0;
    bool name_last = false, usage = false;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--name-last") == 0)
            name_last = true;
        else if (argv[i][0] == '-' || count == 2)
            usage = true;
        else
            paths[count++] = argv[i];
    }
    if (usage || count != 2) {
        fputs("usage: finish <in.ttf> <out> [--name-last]\n  writes <out>.ttf and <out>.woff2\n", stderr);
        return 2;
    }

    Buffer in = {}, ttf = {}, woff2 = {};
    Sfnt font = {};
    const char *error = nullptr;
    int status = 1;

    if (!read_file(paths[0], &in))
        fail(paths[0], strerror(errno));
    else if (!sfnt_read(in.data, in.size, &font, &error) || !hint(in.data, in.size, &ttf, &error)
             || !woff2_encode(ttf.data, ttf.size, name_last, &woff2, &error))
        fail(paths[0], error);
    else if (write_file(paths[1], ".ttf", &ttf) && write_file(paths[1], ".woff2", &woff2))
        status = 0;

    free(font.tables);
    release(&in);
    release(&ttf);
    release(&woff2);
    return status;
}
