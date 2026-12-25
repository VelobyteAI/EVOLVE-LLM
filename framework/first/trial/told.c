#include "callable.h"
#include <stdio.h>
#include <string.h>

uint32_t callable_open(const uint8_t *config, size_t size, const uint32_t *limits, size_t limit_count, uint32_t *offers, size_t offer_count) {
    (void)config; (void)size; (void)limits;
    if (limit_count != 3 || offer_count != 2) return 1;
    offers[0] = 1;
    offers[1] = 0;
    return 0;
}

uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t batch_words, uint32_t *next, size_t next_words) {
    size_t done = 0;
    (void)mode;
    for (size_t at = 0; at < batch_words && batch[at] != UINT32_MAX; at += 6 + (size_t)batch[at + 3]) {
        uint32_t count = batch[at + 3];
        if (batch[at + 2] == 0 && count) {
            fputs("PROMPT", stderr);
            for (uint32_t i = 0; i < count; ++i) fprintf(stderr, " %u", batch[at + 6 + i]);
            fputc('\n', stderr);
        }
        for (uint32_t i = count - batch[at + 5]; i < count && done < next_words; ++i) {
            uint32_t last = batch[at + 6 + i];
            next[done++] = last == 1000 ? 1001 : last == 1001 ? 1002 : last == 1002 ? 151645 : 1000;
        }
    }
    return 0;
}

uint32_t callable_close(void) { return 0; }
