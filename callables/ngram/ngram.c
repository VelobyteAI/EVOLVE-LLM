#include "callable.h"
#include <stdlib.h>
#include <string.h>

enum { header = 6, window = 4096 };

static uint32_t sequences, length, vocabulary, longest;
static uint32_t *held, *staged, *sizes, *bases;

static uint32_t *row(uint32_t *store, uint32_t sequence) {
    return store + (size_t)sequence * length;
}

static uint32_t guess(const uint32_t *history, uint32_t size) {
    uint32_t last = size - 1, best = 0, answer = history[last];
    uint32_t oldest = last > window ? last - window : 0;
    for (uint32_t end = last; end-- > oldest && best < longest;) {
        uint32_t same = 0;
        while (same < longest && same <= end && history[end - same] == history[last - same]) ++same;
        if (same > best) {
            best = same;
            answer = history[end + 1];
        }
    }
    return answer;
}

static int legal(const uint32_t *entry) {
    if (entry[0] >= sequences || entry[1] >= sequences) return 0;
    if (entry[2] > sizes[entry[1]] || (uint64_t)entry[2] + entry[3] + entry[4] > length) return 0;
    if (entry[5] <= entry[4] || entry[5] > (uint64_t)entry[3] + entry[4]) return 0;
    for (uint32_t i = 0; i < entry[3]; ++i)
        if (entry[header + i] >= vocabulary) return 0;
    return 1;
}

uint32_t callable_close(void) {
    free(held);
    free(staged);
    free(sizes);
    free(bases);
    held = staged = sizes = bases = NULL;
    return 0;
}

uint32_t callable_open(const uint8_t *config, size_t bytes, const uint32_t *limits, size_t limit_count,
                       uint32_t *offers, size_t offer_count) {
    if (held || limit_count != 3 || offer_count != 2 || bytes > 2) return 1;
    longest = bytes ? 0 : 3;
    for (size_t i = 0; i < bytes; ++i) {
        if (config[i] < '0' || config[i] > '9') return 1;
        longest = longest * 10 + config[i] - '0';
    }
    sequences = limits[0];
    length = limits[1];
    vocabulary = limits[2];
    if (!longest || !sequences || !length || !vocabulary) return 1;
    held = calloc((size_t)sequences * length, sizeof *held);
    staged = calloc((size_t)sequences * length, sizeof *staged);
    sizes = calloc(sequences, sizeof *sizes);
    bases = calloc(sequences, sizeof *bases);
    if (!held || !staged || !sizes || !bases) {
        callable_close();
        return 1;
    }
    offers[0] = 1;
    offers[1] = length;
    return 0;
}

uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t batch_words, uint32_t *next, size_t next_words) {
    const uint32_t *end = batch + batch_words;
    size_t total = 0;
    if (!held || mode) return 1;
    for (const uint32_t *entry = batch; entry < end; entry += header + entry[3]) {
        if (end - entry < header || !entry[3] || entry[3] > (size_t)(end - entry) - header) return 1;
        total += entry[5];
    }
    if (total != next_words) return 1;
    for (const uint32_t *entry = batch; entry < end; entry += header + entry[3]) {
        if (entry[0] >= sequences) continue;
        bases[entry[0]] = legal(entry) ? entry[2] : CALLABLE_FAILED;
        if (bases[entry[0]] != CALLABLE_FAILED && entry[0] != entry[1])
            memcpy(row(staged, entry[0]), row(held, entry[1]), entry[2] * sizeof *held);
    }
    for (const uint32_t *entry = batch; entry < end; entry += header + entry[3]) {
        uint32_t words = entry[3] + entry[4], want = entry[5];
        if (entry[0] >= sequences || bases[entry[0]] == CALLABLE_FAILED) {
            if (entry[0] < sequences) sizes[entry[0]] = 0;
            for (uint32_t i = 0; i < want; ++i) *next++ = CALLABLE_FAILED;
            continue;
        }
        uint32_t *history = row(held, entry[0]), size = entry[2];
        if (entry[0] != entry[1]) memcpy(history, row(staged, entry[0]), size * sizeof *history);
        for (uint32_t i = 0; i < words; ++i) {
            history[size++] = i < entry[3] ? entry[header + i] : next[-1];
            if (i >= words - want) *next++ = guess(history, size);
        }
        sizes[entry[0]] = size;
    }
    return 0;
}
