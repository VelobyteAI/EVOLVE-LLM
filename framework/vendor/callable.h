#pragma once
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define CALLABLE_FAILED UINT32_MAX
#define CALLABLE_AGAIN (UINT32_MAX - 1)
#define CALLABLE_ANSWER 1u
#define CALLABLE_LATER 0x80000000u
#define CALLABLE_WORDS ((1u << 20) + 6 * 65536u + 1 + (1u << 20))

uint32_t callable_open(const uint8_t *config, size_t config_bytes, const uint32_t *limits, size_t limit_count,
                       uint32_t *offers, size_t offer_count);
uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t batch_words, uint32_t *next, size_t next_words);
uint32_t callable_close(void);

uint32_t callable_extras(uint32_t *words, size_t room);
uint32_t callable_memory(uint32_t *words, size_t room);
int callable_begin(uint32_t *later);
uint32_t callable_submit(uint32_t ticket, uint32_t mode, const uint32_t *batch, size_t batch_words, size_t next_words);
uint32_t callable_collect(uint32_t *ticket, uint32_t *count, uint32_t *next, size_t next_words);

#ifdef __cplusplus
}
#endif
