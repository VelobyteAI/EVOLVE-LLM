#include "callable.h"
#include <string.h>
#include <time.h>

uint32_t callable_open(const uint8_t *config, size_t size, const uint32_t *limits, size_t limit_count,
                       uint32_t *offers, size_t offer_count) {
    (void)config;
    (void)size;
    (void)limits;
    if (limit_count != 3 || offer_count != 2) return 1;
    offers[0] = 1;
    offers[1] = 0;
    return 0;
}

uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t batch_words, uint32_t *next, size_t next_words) {
    (void)mode;
    (void)batch;
    (void)batch_words;
    nanosleep(&(struct timespec){0, 40000000}, NULL);
    for (size_t i = 0; i < next_words; ++i) next[i] = 1000;
    return 0;
}

uint32_t callable_close(void) {
    return 0;
}
