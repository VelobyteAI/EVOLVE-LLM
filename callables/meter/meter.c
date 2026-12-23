#define _GNU_SOURCE
#include "callable.h"
#include <dlfcn.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

enum { header = 6, path_bytes = 4096 };

struct totals {
    uint64_t steps, entries, tokens, drawn, answers, borrowed, failures, nanoseconds;
};

static void *library;
static struct totals *totals;
static uint32_t (*step)(uint32_t, const uint32_t *, size_t, uint32_t *, size_t);
static uint32_t (*finish)(void);
static uint32_t (*more)(uint32_t *, size_t);
static uint32_t sequences;
static FILE *trace;
static const uint32_t *said;
enum { rows = 256, longest = 16384 };
static uint32_t held[rows][longest];

static void noted(const uint32_t *entry) {
    uint32_t seat = entry[0], source = entry[1], keep = entry[2], count = entry[3];
    if (seat >= rows || source >= rows || keep > longest || count > longest - keep) return;
    if (seat != source) memmove(held[seat], held[source], keep * sizeof(uint32_t));
    memcpy(held[seat] + keep, entry + header, count * sizeof(uint32_t));
    uint64_t name = 1469598103934665603u;
    for (size_t i = 3; i < 13 && i < keep + count; ++i) name = (name ^ held[seat][i]) * 1099511628211u;
    fprintf(trace, "%lu %u %u %u %u |", (unsigned long)totals->steps, seat, source, keep, count);
    if (said) {
        for (uint32_t i = 0; i < said[0]; ++i) fputc(said[1 + i] >= 32 && said[1 + i] < 127 ? (int)said[1 + i] : ' ', trace);
        said += 1 + said[0];
    }
    fputc('\n', trace);
    (void)name;
}

static uint64_t clock_now(void) {
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (uint64_t)now.tv_sec * 1000000000u + (uint64_t)now.tv_nsec;
}

static size_t word(const uint8_t *text, size_t bytes, char *out) {
    const uint8_t *end = memchr(text, ' ', bytes);
    size_t size = end ? (size_t)(end - text) : bytes;
    if (!size || size >= path_bytes) return 0;
    memcpy(out, text, size);
    out[size] = 0;
    return size;
}

static struct totals *report(const char *path) {
    int file = open(path, O_RDWR | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
    if (file < 0) return NULL;
    void *page = ftruncate(file, sizeof *totals) ? MAP_FAILED
        : mmap(NULL, sizeof *totals, PROT_READ | PROT_WRITE, MAP_SHARED, file, 0);
    close(file);
    return page == MAP_FAILED ? NULL : page;
}

uint32_t callable_open(const uint8_t *config, size_t bytes, const uint32_t *limits, size_t limit_count,
                       uint32_t *offers, size_t offer_count) {
    char target[path_bytes], inner[path_bytes];
    if (library) return 1;
    size_t first = word(config, bytes, target);
    if (!first || first == bytes) return 1;
    size_t second = word(config + first + 1, bytes - first - 1, inner);
    if (!second) return 1;
    size_t used = first + 1 + second;
    used += used < bytes;
    library = dlopen(inner, RTLD_NOW | RTLD_LOCAL);
    if (!library) return 1;
    uint32_t (*start)(const uint8_t *, size_t, const uint32_t *, size_t, uint32_t *, size_t);
    *(void **)&start = dlsym(library, "callable_open");
    *(void **)&step = dlsym(library, "callable_step");
    *(void **)&finish = dlsym(library, "callable_close");
    *(void **)&more = dlsym(library, "callable_extras");
    sequences = limit_count ? limits[0] : 0;
    totals = report(target);
    trace = fopen("trace", "w");
    if (!trace) return 1;
    setvbuf(trace, NULL, _IOLBF, 0);
    if (!start || !step || !finish || !totals) return 1;
    return start(config + used, bytes - used, limits, limit_count, offers, offer_count);
}

uint32_t callable_extras(uint32_t *words, size_t room) {
    const char *menu = "{\"temperature\": {\"form\": \"number\", \"state\": \"same\"}, \"cache_salt\": {\"form\": \"text\", \"state\": \"same\"}}";
    uint32_t size = (uint32_t)strlen(menu);
    if (room < 3 + size) return 0;
    words[0] = sequences;
    words[1] = 256;
    words[2] = size;
    for (uint32_t i = 0; i < size; ++i) words[3 + i] = (uint8_t)menu[i];
    return 3 + size;
}

uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t batch_words, uint32_t *next, size_t next_words) {
    uint64_t began = clock_now();
    size_t end = 0;
    while (end < batch_words && batch[end] != UINT32_MAX) end += header + (size_t)batch[end + 3];
    said = end < batch_words ? batch + end + 1 : NULL;
    uint32_t result = step(mode, batch, end, next, next_words);
    totals->nanoseconds += clock_now() - began;
    const char *pause = getenv("STEP_US");
    if (pause) usleep((useconds_t)atoi(pause));
    totals->steps += 1;
    totals->failures += result != 0;
    for (size_t at = 0; at + header <= batch_words && batch[at] != UINT32_MAX; at += header + (size_t)batch[at + 3]) {
        noted(batch + at);
        totals->entries += 1;
        totals->tokens += batch[at + 3];
        totals->drawn += batch[at + 4];
        totals->answers += batch[at + 5];
        if (batch[at] != batch[at + 1]) totals->borrowed += batch[at + 2];
    }
    return result;
}

uint32_t callable_close(void) {
    if (!library) return 0;
    uint32_t result = finish ? finish() : 0;
    if (totals) munmap(totals, sizeof *totals);
    dlclose(library);
    library = NULL;
    totals = NULL;
    return result;
}
