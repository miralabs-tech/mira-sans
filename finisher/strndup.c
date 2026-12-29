#include <stdlib.h>
#include <string.h>

char *strndup(const char *text, size_t length);

char *strndup(const char *text, size_t length)
{
    size_t size = 0;
    while (size < length && text[size])
        size++;
    char *copy = malloc(size + 1);
    if (copy) {
        memcpy(copy, text, size);
        copy[size] = '\0';
    }
    return copy;
}
