#include "callable.h"
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum { header = 6, most = 64, longest = 4096 };

static uint32_t limit[3], held[most][longest], before[most][longest], sizes[most], old[most], copied[most], answers[longest], calls;
static char fault[32];

static int is(const char *name) {
    return !strcmp(fault, name);
}

static uint32_t choose(const uint32_t *history, uint32_t size) {
    uint32_t value = 2166136261u;
    for (uint32_t i = 0; i < size; ++i) value = (value ^ history[i]) * 16777619u;
    return (value ^ value >> 15) % limit[2];
}

uint32_t callable_open(const uint8_t *config, size_t bytes, const uint32_t *limits, size_t limit_count,
                       uint32_t *offers, size_t offer_count) {
    if (limit_count != 3 || offer_count != 2 || bytes >= sizeof fault) return 1;
    if (limits[0] > most || limits[1] > longest) return 1;
    memcpy(fault, config, bytes);
    memcpy(limit, limits, sizeof limit);
    offers[0] = 2;
    offers[1] = 8;
    return is("open");
}

uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t batch_words, uint32_t *next, size_t next_words) {
    const uint32_t *start = next;
    ++calls;
    memcpy(before, held, sizeof held);
    memcpy(old, sizes, sizeof sizes);
    if (is("status") && calls % 7 == 0) return 1;
    for (size_t place = 0, order = 0; place < batch_words; ++order) {
        const uint32_t *entry = batch + place, *tokens = entry + header;
        uint32_t sequence = entry[0], source = entry[1], keep = entry[2], count = entry[3], draw = entry[4];
        uint32_t want = entry[5], total = count + draw;
        uint32_t *history = held[sequence];
        int bad = want <= draw || want > total;
        place += header + count;
        if (is("source")) source = sequence;
        if (is("rollback") && keep && source == sequence) keep = old[sequence];
        if (is("fresh") && !keep) keep = old[sequence];
        if (keep + count + draw > limit[1]) keep = limit[1] - count - draw;
        if (is("snapshot")) memmove(history, held[source], keep * sizeof *history);
        else memcpy(history, before[source], keep * sizeof *history);
        if (is("cut") && source == sequence && keep < copied[sequence]) history[0] ^= keep > 0;
        if (source != sequence || keep < copied[sequence]) copied[sequence] = keep;
        if (is("steal") && source != sequence) sizes[source] = 0, memset(held[source], 0, sizeof held[source]);
        for (uint32_t i = 0; i < count; ++i) bad |= tokens[i] >= limit[2];
        if (bad && !is("illegal")) {
            for (uint32_t i = 0; i < want; ++i) *next++ = CALLABLE_FAILED;
            sizes[sequence] = 0;
            continue;
        }
        if (bad) want = 1;
        for (uint32_t i = 0; i < total; ++i) {
            uint32_t token = i < count ? tokens[i] : answers[i - 1];
            if (is("draw") && i > count) token = tokens[0];
            history[keep + i] = token;
            answers[i] = choose(history, keep + i + 1);
            if (is("batch") && order) answers[i] = (answers[i] + 1) % limit[2];
            if (is("chunk") && i + 1 < count) answers[i] = 0;
            if (is("mode") && mode) answers[i] = (answers[i] + 1) % limit[2];
            if (is("range") && calls % 5 == 0) answers[i] = limit[2];
            if (is("partial") && calls % 5 == 0 && i + want == total && want > 1) answers[i] = CALLABLE_FAILED;
            if (is("failure") && calls % 5 == 0) answers[i] = CALLABLE_FAILED;
        }
        memcpy(next, is("want") ? answers : answers + total - want, want * sizeof *next);
        next += entry[5];
        sizes[sequence] = keep + count + draw;
        if (is("idle")) held[(sequence + 1) % limit[0]][0] ^= 1;
    }
    if (is("overrun")) *next = 0;
    if (is("short") && next == start + next_words) next[-1] = 0xa5a5a5a5;
    if (is("scribble")) ((uint32_t *)batch)[0] ^= 1;
    return 0;
}

uint32_t callable_close(void) {
    if (is("child") && !fork()) {
        sleep(2);
        _exit(0);
    }
    return is("close");
}
