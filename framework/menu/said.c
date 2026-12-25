#include "callable.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static char menu[4096];
static uint32_t bytes, sequences;

uint32_t callable_open(const uint8_t *config, size_t size, const uint32_t *limits, size_t limit_count,
                       uint32_t *offers, size_t offer_count) {
    if (size >= sizeof menu || limit_count != 3 || offer_count != 2) return 1;
    memcpy(menu, config, size);
    bytes = (uint32_t)size;
    sequences = limits[0];
    if (menu[0] == '#') {
        sequences = (uint32_t)strtoul(menu + 1, NULL, 10);
        bytes = 0;
    }
    offers[0] = 1;
    offers[1] = 0;
    return 0;
}

uint32_t callable_extras(uint32_t *words, size_t room) {
    if (room < 3 + bytes) return 0;
    words[0] = sequences;
    words[1] = 256;
    words[2] = bytes;
    for (uint32_t i = 0; i < bytes; ++i) words[3 + i] = (uint8_t)menu[i];
    return 3 + bytes;
}

#ifdef WHOLE
uint32_t callable_memory(uint32_t *words, size_t room) {
    if (room < 2) return 0;
    words[0] = WHOLE;
    words[1] = 16;
    return 2;
}
#endif

uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t batch_words, uint32_t *next, size_t next_words) {
    size_t at = 0;
    (void)mode;
    while (at < batch_words && batch[at] != UINT32_MAX) at += 6 + (size_t)batch[at + 3];
    if (++at < batch_words) {
        fputs("settings", stderr);
        for (uint32_t i = 0; i < batch[at]; ++i) fprintf(stderr, " %u", batch[at + 1 + i]);
        fputc('\n', stderr);
    }
    for (size_t i = 0; i < next_words; ++i) next[i] = 1000;
    return 0;
}

uint32_t callable_close(void) {
    return 0;
}
