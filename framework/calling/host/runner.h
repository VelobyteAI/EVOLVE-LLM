#pragma once
#include "callable.h"
#include <stddef.h>
#include <stdint.h>

enum { widest = 1 << 20, longest = 3 + CALLABLE_WORDS, facts = 8192 };

_Noreturn void run(const char *library, const uint8_t *config, size_t size, const uint32_t *limits, size_t count, int line);
