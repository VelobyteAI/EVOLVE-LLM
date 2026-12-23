#include "callable.h"
#include <string.h>
#include <time.h>

static uint32_t seats;

uint32_t callable_open(const uint8_t *config, size_t size, const uint32_t *limits, size_t limit_count,
                       uint32_t *offers, size_t offer_count) {
    (void)config;
    (void)size;
    if (limit_count != 3 || offer_count != 2) return 1;
    seats = limits[0];
    offers[0] = 1;
    offers[1] = 0;
    return 0;
}

uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t batch_words, uint32_t *next, size_t next_words) {
    size_t done = 0;
    (void)mode;
    nanosleep(&(struct timespec){0, 5000000}, NULL);
    for (size_t at = 0; at < batch_words && batch[at] != UINT32_MAX; at += 6 + (size_t)batch[at + 3])
        for (uint32_t i = batch[at + 3] - batch[at + 5]; i < batch[at + 3] && done < next_words; ++i)
            next[done++] = 1000 + (uint32_t)((batch[at + 6 + i] * 7919ull + 13) % 20011);
    return 0;
}

uint32_t callable_close(void) {
    return 0;
}

uint32_t callable_extras(uint32_t *words, size_t room) {
    const char *menu = "{\"tenant\": {\"form\": \"text\", \"state\": \"same\"}}";
    uint32_t size = (uint32_t)strlen(menu);
    if (room < 3 + size) return 0;
    words[0] = seats;
    words[1] = 65536;
    words[2] = size;
    for (uint32_t i = 0; i < size; ++i) words[3 + i] = (uint8_t)menu[i];
    return 3 + size;
}
