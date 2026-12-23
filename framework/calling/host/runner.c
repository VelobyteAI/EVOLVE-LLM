#include "runner.h"
#include "callable.h"
#include <dlfcn.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static struct {
    uint32_t (*open)(const uint8_t *, size_t, const uint32_t *, size_t, uint32_t *, size_t);
    uint32_t (*step)(uint32_t, const uint32_t *, size_t, uint32_t *, size_t);
    uint32_t (*close)(void);
    uint32_t (*extras)(uint32_t *, size_t);
    int (*begin)(uint32_t *);
    uint32_t (*submit)(uint32_t, uint32_t, const uint32_t *, size_t, size_t);
    uint32_t (*collect)(uint32_t *, uint32_t *, uint32_t *, size_t);
} callable;

static int line;
static uint32_t work[3 + widest], answers[3 + widest];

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
    answers[0] = ticket;
    answers[1] = status;
    answers[2] = status ? 0 : count;
    put(answers, 4 * (3 + (size_t)answers[2]));
}

static size_t question(void) {
    uint32_t size;
    get(&size, sizeof size);
    if (size < 1 || size > 3 + widest) end(1);
    get(work, 4 * (size_t)size);
    if (size > 3 && work[2] <= widest) return size - 3;
    answer(work[0], CALLABLE_FAILED, 0);
    return 0;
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
    uint32_t offers[2 + facts] = {1, 5, 0, 0, 0, limits[0], 0};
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
    *(void **)&callable.begin = dlsym(code, "callable_begin");
    *(void **)&callable.submit = dlsym(code, "callable_submit");
    *(void **)&callable.collect = dlsym(code, "callable_collect");
    int async = callable.begin && callable.submit && callable.collect;
    if (!callable.open || !callable.close || !(async || callable.step) ||
        callable.open(config, size, limits, count, offers + 2, 2) || !offers[2]) {
        fprintf(stderr, "%s did not open\n", library);
        _exit(1);
    }
    int watch = async ? callable.begin(offers + 4) : -1;
    if (async && watch < 0) end(1);
    if (callable.extras) {
        uint32_t more = callable.extras(offers + 5, facts - 3);
        if (more < 2 || more > facts - 3) end(1);
        offers[1] = 3 + more;
    }
    offers[0] = 0;
    put(offers, 4 * (2 + (size_t)offers[1]));
    if (async) many(watch);
    one_at_a_time();
    _exit(0);
}
