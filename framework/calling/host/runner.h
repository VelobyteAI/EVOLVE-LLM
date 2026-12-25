#pragma once
#include "callable.h"
#include <stddef.h>
#include <stdint.h>

enum { widest = 1 << 20, longest = 3 + CALLABLE_WORDS, facts = 8192, header = 6 };

enum { offer_modes, offer_draw, offer_later, offer_whole, offer_step, offer_sequences, offer_settings, offer_bytes, offer_menu };

static inline size_t entry_words(const uint32_t *batch, size_t words) {
    return words >= header && batch[0] != UINT32_MAX && batch[3] <= words - header ? header + (size_t)batch[3] : 0;
}

_Noreturn void run(const char *library, const uint8_t *config, size_t size, const uint32_t *limits, size_t count, int line);
