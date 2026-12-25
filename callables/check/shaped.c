#include "callable.h"
#include <stdio.h>
#include <string.h>

#define AGAIN (CALLABLE_FAILED - 1)

enum { header = 6, most = 64, longest = 4096, schemas = 64, widest = 4096 };

static struct text {
    uint32_t size, tokens[longest], chosen[longest + 1];
} held[most], before[most];
static struct schema {
    uint32_t size, asked;
    uint8_t bytes[widest];
} known[schemas];
static uint32_t limit[3], late, end, put_off;

struct setting {
    const uint32_t *bytes;
    uint32_t size;
};

static struct setting given(const uint32_t *words, uint32_t size, uint32_t place) {
    for (uint32_t at = 0; at + 2 <= size; at += 2 + words[at + 1])
        if (words[at] == place) return (struct setting){words + at + 2, words[at + 1]};
    return (struct setting){NULL, 0};
}

static struct schema *find(struct setting value) {
    uint8_t bytes[widest];
    if (value.size > widest) return NULL;
    for (uint32_t i = 0; i < value.size; ++i) bytes[i] = (uint8_t)value.bytes[i];
    for (struct schema *one = known; one < known + schemas; ++one) {
        if (one->size == value.size && !memcmp(one->bytes, bytes, value.size)) return one;
        if (one->size) continue;
        memcpy(one->bytes, bytes, value.size);
        one->size = value.size;
        return one;
    }
    return NULL;
}

static int holds(struct setting value, const char *word) {
    size_t size = strlen(word), same = 0;
    for (uint32_t i = 0; i < value.size && same < size; ++i) {
        if (i + size > value.size) return 0;
        for (same = 0; same < size && value.bytes[i + same] == (uint8_t)word[same]; ++same) {}
    }
    return same == size;
}

static uint32_t choose(const uint32_t *tokens, uint32_t size) {
    uint32_t value = 2166136261u;
    for (uint32_t i = 0; i < size; ++i) value = (value ^ tokens[i]) * 16777619u;
    return (value ^ value >> 15) % limit[2];
}

static uint32_t shaped(uint32_t size, uint32_t begins) {
    static const char reply[] = "{\"ok\":true}";
    if (size < begins) return 0;
    uint32_t at = size - begins;
    return at + 1 < sizeof reply ? (uint32_t)(reply[at] - '!') : end;
}

uint32_t callable_open(const uint8_t *config, size_t bytes, const uint32_t *limits, size_t limit_count,
                       uint32_t *offers, size_t offer_count) {
    char line[64] = {0};
    if (limit_count != 3 || offer_count != 2 || bytes >= sizeof line) return 1;
    if (limits[0] > most || limits[1] > longest) return 1;
    memcpy(line, config, bytes);
    memcpy(limit, limits, sizeof limit);
    offers[0] = 1;
    offers[1] = 0;
    return sscanf(line, "%u %u", &late, &end) != 2 || end >= limit[2];
}

uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t batch_words, uint32_t *next, size_t next_words) {
    size_t entries = 0;
    (void)mode, (void)next_words;
    while (entries < batch_words && batch[entries] != UINT32_MAX) entries += header + batch[entries + 3];
    const uint32_t *settings = entries < batch_words ? batch + entries + 1 : NULL;
    memcpy(before, held, sizeof held);
    for (size_t place = 0; place < entries;) {
        const uint32_t *entry = batch + place, *tokens = entry + header;
        uint32_t keep = entry[2], count = entry[3], want = entry[5], size = settings ? *settings++ : 0, verdict = 0;
        const uint32_t *own = settings;
        const struct text *source = before + entry[1];
        struct text *text = held + entry[0];
        struct setting format = {NULL, 0}, begins = {NULL, 0};
        place += header + count;
        if (size) format = given(own, size, 0), begins = given(own, size, 1), settings += size;
        if (holds(format, "\"text\"") && !begins.size) format.size = 0;
        uint32_t start = 0;
        for (uint32_t i = 0; i < begins.size; ++i)
            if (begins.bytes[i] >= '0' && begins.bytes[i] <= '9') start = start * 10 + begins.bytes[i] - '0';
        if (keep > source->size || keep + count > limit[1] || want > count) verdict = CALLABLE_FAILED;
        if (format.size && !verdict) {
            struct schema *schema = find(format);
            if (!schema || !begins.size) verdict = CALLABLE_FAILED;
            else if (holds(format, "refused")) verdict = CALLABLE_FAILED;
            else if (want && schema->asked < late) ++schema->asked, ++put_off, verdict = AGAIN;
        }
        struct text made = {0};
        if (!verdict) {
            memcpy(made.tokens, source->tokens, keep * sizeof *tokens);
            memcpy(made.chosen, source->chosen, (keep + 1) * sizeof *tokens);
        }
        for (uint32_t i = 0; i < count && !verdict; ++i) {
            uint32_t token = tokens[i], length = keep + i + 1;
            if (token >= CALLABLE_LATER) {
                uint32_t at = token - CALLABLE_LATER;
                token = at && at <= source->size ? source->chosen[at] : CALLABLE_FAILED;
            }
            if (token == AGAIN) verdict = AGAIN;
            else if (token >= limit[2]) verdict = CALLABLE_FAILED;
            if (verdict) break;
            made.tokens[length - 1] = token;
            made.chosen[length] = format.size ? shaped(length, start) : choose(made.tokens, length);
            made.size = length;
        }
        if (verdict == AGAIN) {
            made.size = keep + count;
            for (uint32_t i = 0; i <= made.size; ++i) made.chosen[i] = AGAIN;
        }
        for (uint32_t i = 0; i < want; ++i) *next++ = verdict ? verdict : made.chosen[made.size - want + 1 + i];
        *text = made;
    }
    return 0;
}

uint32_t callable_extras(uint32_t *words, size_t room) {
    const char *menu = "{\"response_format\": {\"form\": \"anything\", \"state\": \"same\"}, \"reply_begins\": {\"form\": [], \"state\": \"same\"}}";
    uint32_t size = (uint32_t)strlen(menu);
    if (room < 3 + size) return 0;
    words[0] = limit[0];
    words[1] = widest;
    words[2] = size;
    for (uint32_t i = 0; i < size; ++i) words[3 + i] = (uint8_t)menu[i];
    return 3 + size;
}

uint32_t callable_close(void) {
    fprintf(stderr, "not ready %u times\n", put_off);
    return 0;
}
