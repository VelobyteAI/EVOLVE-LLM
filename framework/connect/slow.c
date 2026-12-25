#include "callable.h"
#include <string.h>
#include <time.h>

#ifndef TEXTS
#define TEXTS limits[0]
#endif

static uint32_t whole;

uint32_t callable_open(const uint8_t *config, size_t size, const uint32_t *limits, size_t limit_count,
                       uint32_t *offers, size_t offer_count) {
    (void)config;
    (void)size;
    if (limit_count != 3 || offer_count != 2) return 1;
    whole = limits[1] * TEXTS;
    offers[0] = 1;
    offers[1] = 0;
    return 0;
}

uint32_t callable_memory(uint32_t *words, size_t room) {
    if (room < 2) return 0;
    words[0] = whole;
    words[1] = 1;
    return 2;
}

uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t batch_words, uint32_t *next, size_t next_words) {
    size_t done = 0;
    (void)mode;
    nanosleep(&(struct timespec){0, 40000000}, NULL);
    for (size_t at = 0; at < batch_words && batch[at] != UINT32_MAX; at += 6 + (size_t)batch[at + 3])
        for (uint32_t i = batch[at + 3] - batch[at + 5]; i < batch[at + 3] && done < next_words; ++i)
            next[done++] = 1000 + (uint32_t)((batch[at + 6 + i] * 7919ull + 13) % 20011);
    return 0;
}

uint32_t callable_close(void) {
    return 0;
}
