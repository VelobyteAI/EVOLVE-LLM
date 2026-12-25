#include "runner.h"
#include <dlfcn.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

enum { took = 3, tell = 4 };

static struct {
    uint32_t (*open)(const uint8_t *, size_t, const uint32_t *, size_t, uint32_t *, size_t);
    uint32_t (*step)(uint32_t, const uint32_t *, size_t, uint32_t *, size_t);
    uint32_t (*close)(void);
    uint32_t (*extras)(uint32_t *, size_t);
    uint32_t (*memory)(uint32_t *, size_t);
    int (*begin)(uint32_t *);
    uint32_t (*submit)(uint32_t, uint32_t, const uint32_t *, size_t, size_t);
    uint32_t (*collect)(uint32_t *, uint32_t *, uint32_t *, size_t);
} callable;

static int line;
static uint32_t work[longest], answers[3 + widest + 2];

static struct call {
    uint32_t ticket, wanted, tells;
    uint64_t asked;
} *calls;

static size_t flying, seats;
static uint64_t last;

static uint64_t microseconds(void) {
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (uint64_t)now.tv_sec * 1000000 + (uint64_t)now.tv_nsec / 1000;
}

static void end(int status) {
    callable.close();
    _exit(status);
}

static void get(void *data, size_t bytes) {
    for (char *at = data; bytes;) {
        ssize_t count = read(line, at, bytes);
        if (count <= 0) end(0);
        at += count;
        bytes -= (size_t)count;
    }
}

static void put(const void *data, size_t bytes) {
    for (const char *at = data; bytes;) {
        ssize_t count = write(line, at, bytes);
        if (count <= 0) end(0);
        at += count;
        bytes -= (size_t)count;
    }
}

static void answer(uint32_t ticket, uint32_t status, uint32_t count) {
    uint64_t now = microseconds();
    size_t i = 0;
    while (i < flying && calls[i].ticket != ticket) ++i;
    if (i < flying) {
        struct call c = calls[i];
        calls[i] = calls[--flying];
        if (c.tells && !status && count >= c.wanted) {
            uint32_t *report = answers + 3 + c.wanted;
            uint64_t since = now - (c.asked > last ? c.asked : last);
            memmove(report + 2, report, 4 * (size_t)(count - c.wanted));
            report[0] = took;
            report[1] = since > UINT32_MAX ? UINT32_MAX : (uint32_t)since;
            count += 2;
        }
        last = now;
    }
    answers[0] = ticket;
    answers[1] = status;
    answers[2] = status ? 0 : count;
    put(answers, 4 * (3 + (size_t)answers[2]));
}

static uint32_t tells(const uint32_t *more, size_t words, size_t entries) {
    size_t at = 0;
    while (entries-- && at < words) at += 1 + (size_t)more[at];
    while (at < words && more[at] && more[at] < tell) at += more[at] == 1 ? 5 : 4;
    return at < words && more[at] == tell;
}

static size_t noticed(size_t words) {
    const uint32_t *batch = work + 3;
    size_t at = 0, entries = 0;
    for (size_t size; (size = entry_words(batch + at, words - at)); at += size) ++entries;
    int marked = at < words && batch[at] == UINT32_MAX;
    if (flying == seats) {
        struct call *more = realloc(calls, (2 * seats + 8) * sizeof *calls);
        if (!more) end(1);
        calls = more;
        seats = 2 * seats + 8;
    }
    calls[flying++] = (struct call){work[0], work[2], marked && tells(batch + at + 1, words - at - 1, entries), microseconds()};
    return marked && !callable.extras ? at : words;
}

static size_t question(void) {
    uint32_t size;
    get(&size, sizeof size);
    if (size <= 3 || size > longest) end(1);
    get(work, 4 * (size_t)size);
    return noticed(size - 3);
}

static void one_at_a_time(void) {
    for (;;) {
        size_t words = question();
        if (words) answer(work[0], callable.step(work[1], work + 3, words, answers + 3, work[2]), work[2]);
    }
}

static void many(int watch) {
    struct pollfd events[2] = {{line, POLLIN, 0}, {watch, POLLIN, 0}};
    for (;;) {
        if (poll(events, 2, -1) < 0) continue;
        if (events[0].revents) {
            size_t words = question();
            if (words && callable.submit(work[0], work[1], work + 3, words, work[2])) end(1);
        }
        for (uint32_t ticket, count, state; (state = callable.collect(&ticket, &count, answers + 3, widest));) {
            if (state != CALLABLE_ANSWER) end(1);
            answer(ticket, 0, count);
        }
    }
}

void run(const char *library, const uint8_t *config, size_t size, const uint32_t *limits, size_t count, int to) {
    uint32_t offers[2 + facts] = {1, offer_menu}, *offer = offers + 2;
    offer[offer_sequences] = limits[0];
    void *code = dlopen(library, RTLD_NOW | RTLD_LOCAL);
    line = to;
    if (!code) {
        fprintf(stderr, "%s\n", dlerror());
        _exit(1);
    }
    *(void **)&callable.open = dlsym(code, "callable_open");
    *(void **)&callable.step = dlsym(code, "callable_step");
    *(void **)&callable.close = dlsym(code, "callable_close");
    *(void **)&callable.extras = dlsym(code, "callable_extras");
    *(void **)&callable.memory = dlsym(code, "callable_memory");
    *(void **)&callable.begin = dlsym(code, "callable_begin");
    *(void **)&callable.submit = dlsym(code, "callable_submit");
    *(void **)&callable.collect = dlsym(code, "callable_collect");
    int async = callable.begin && callable.submit && callable.collect;
    if (!callable.open || !callable.close || !(async || callable.step) ||
        callable.open(config, size, limits, count, offer + offer_modes, 2) || !offer[offer_modes]) {
        fprintf(stderr, "%s did not open\n", library);
        _exit(1);
    }
    int watch = async ? callable.begin(offer + offer_later) : -1;
    if (async && watch < 0) end(1);
    if (callable.extras) {
        uint32_t more = callable.extras(offer + offer_sequences, facts - offer_sequences);
        if (more < 3 || more > facts - offer_sequences || offer[offer_bytes] > more - 3) end(1);
        offers[1] = offer_sequences + more;
    }
    if (callable.memory) {
        uint32_t told[64] = {0}, words = callable.memory(told, 64);
        if (words && (words < 2 || words > 64 || !told[0] || !told[1])) {
            fprintf(stderr, "%s did not tell how much memory its sequences share\n", library);
            end(1);
        }
        if (words) {
            offer[offer_whole] = told[0];
            offer[offer_step] = told[1];
        }
    }
    offers[0] = 0;
    put(offers, 4 * (2 + (size_t)offers[1]));
    if (async) many(watch);
    one_at_a_time();
    _exit(0);
}
