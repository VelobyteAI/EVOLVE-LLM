#include "callable.h"
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <unistd.h>

enum { header = 6, most = 64, longest = 4096 };

static uint32_t limit[3], held[most][longest], before[most][longest], sizes[most], old[most], copied[most], answers[longest], calls;
static char fault[32];

static struct reply {
    struct reply *next;
    uint32_t ticket, count, words[];
} *first, **last = &first;
static int watch = -1;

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
    if (is("sum")) {
        next[0] = 0;
        for (size_t i = 0; i < batch_words; ++i) next[0] = next[0] * 31 + batch[i];
        return 0;
    }
    memcpy(before, held, sizeof held);
    memcpy(old, sizes, sizeof sizes);
    if (is("status") && calls % 7 == 0) return 1;
    for (size_t place = 0, order = 0; place < batch_words && batch[place] != UINT32_MAX; ++order) {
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
        uint32_t head = tokens[0];
        if (head >= CALLABLE_LATER && head - CALLABLE_LATER && head - CALLABLE_LATER <= old[source])
            head = choose(before[source], head - CALLABLE_LATER - is("named"));
        bad |= head >= limit[2];
        for (uint32_t i = 1; i < count; ++i) bad |= tokens[i] >= limit[2];
        if (bad && !is("illegal")) {
            for (uint32_t i = 0; i < want; ++i) *next++ = CALLABLE_FAILED;
            sizes[sequence] = 0;
            continue;
        }
        if (bad) want = 1;
        for (uint32_t i = 0; i < total; ++i) {
            uint32_t token = !i ? head : i < count ? tokens[i] : answers[i - 1];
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

uint32_t callable_extras(uint32_t *words, size_t room) {
    const char *menu = "{\"seed\": {\"form\": \"number\", \"state\": \"same\"}}";
    uint32_t size = (uint32_t)strlen(menu);
    if (room < 3 + size) return 0;
    words[0] = limit[0];
    words[1] = 0;
    words[2] = size;
    for (uint32_t i = 0; i < size; ++i) words[3 + i] = (uint8_t)menu[i];
    return 3 + size;
}

#ifdef WHOLE
#ifndef WORDS
#define WORDS 2
#endif

uint32_t callable_memory(uint32_t *words, size_t room) {
    if (room < 2) return 0;
    words[0] = WHOLE;
    words[1] = 16;
    return WORDS;
}
#endif

int callable_begin(uint32_t *later) {
    *later = 1;
    return watch = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK);
}

uint32_t callable_submit(uint32_t ticket, uint32_t mode, const uint32_t *batch, size_t batch_words, size_t next_words) {
    struct reply *reply = malloc(sizeof *reply + 4 * next_words);
    if (!reply || callable_step(mode, batch, batch_words, reply->words, next_words)) return 1;
    reply->next = NULL;
    reply->ticket = ticket;
    reply->count = (uint32_t)next_words;
    if (is("swap") && first) {
        reply->ticket = first->ticket;
        first->ticket = ticket;
    }
    *last = reply;
    last = &reply->next;
    return eventfd_write(watch, 1) ? 1 : 0;
}

uint32_t callable_collect(uint32_t *ticket, uint32_t *count, uint32_t *next, size_t next_words) {
    struct reply *reply = first;
    eventfd_t seen;
    if (!reply) return (void)eventfd_read(watch, &seen), 0;
    if (reply->count > next_words) return CALLABLE_FAILED;
    *ticket = reply->ticket;
    *count = reply->count;
    memcpy(next, reply->words, 4 * (size_t)reply->count);
    first = reply->next;
    if (!first) last = &first;
    free(reply);
    return CALLABLE_ANSWER;
}

uint32_t callable_close(void) {
    if (is("child") && !fork()) {
        sleep(2);
        _exit(0);
    }
    return is("close");
}
