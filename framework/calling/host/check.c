#include "callable.h"
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

uint32_t llm_open(const uint8_t *, size_t, const uint32_t *, size_t, uint32_t *, size_t);
uint32_t llm_submit(uint32_t, const uint32_t *, size_t);
uint32_t llm_collect(uint32_t *, size_t, uint32_t *, size_t);
uint32_t llm_close(uint32_t);

enum { most = 1 << 20, names = 1 << 16 };

static uint32_t said[4096], head[4], got[256];

static void expect(int good, const char *what) {
    printf("%s host %s\n", good ? "ok  " : "FAIL", what);
    if (!good) exit(1);
}

static uint32_t next(void) {
    for (int tries = 0; tries < 100; ++tries) {
        uint32_t state = llm_collect(head, 4, got, 256);
        if (state) return state;
        poll(&(struct pollfd){(int)said[0], POLLIN, 0}, 1, 100);
    }
    return 0;
}

static uint32_t ask(uint32_t port, const uint32_t *words, size_t count) {
    return llm_submit(port, words, count) ? 0 : next();
}

static void refusals(uint32_t port, uint32_t *long_one, size_t words) {
    uint32_t plain[] = {30, 0, 2, 0, 0, 0, 2, 0, 2, 11, 12}, more[] = {31, 0, 1, 0, 0, 2, 1, 0, 1, 13}, good = 0, failed = 0;
    if (getenv("SUM")) return;
    llm_submit(port, plain, 11);
    long_one[3] = long_one[4] = 1;
    llm_submit(port, long_one, words);
    llm_submit(port, more, 10);
    for (int k = 0; k < 3; ++k) {
        if (next() != 1) break;
        if (head[1] == 21) failed += head[2] == CALLABLE_FAILED && !head[3];
        else good += !head[2] && head[3] == (head[1] == 30 ? 2u : 1u) && got[0] < 1000;
    }
    expect(failed == 1 && good == 2, "a message that is one word longer fails alone, amid others");
    more[3] = 2;
    more[4] = 1;
    expect(ask(port, more, 10) == 1 && head[1] == 31 && head[2] == CALLABLE_FAILED, "what builds on it fails too");
    plain[3] = plain[4] = 2;
    expect(ask(port, plain, 11) == 1 && !head[2] && got[0] < 1000, "its sequences serve again once they start afresh");
    more[4] = 2;
    expect(ask(port, more, 10) == 1 && !head[2] && got[0] < 1000, "and can be built on again");
    plain[2] = most + 1;
    expect(ask(port, plain, 11) == 1 && head[2] == CALLABLE_FAILED, "a message that wants too many answers fails");
}

static void lengths(uint32_t ports, size_t longest) {
    uint32_t *long_one = calloc(longest + 1, sizeof *long_one), sum = 0;
    if (!long_one) exit(1);
    if (getenv("SUM")) {
        memcpy(long_one, (uint32_t[]){20, 0, 1}, 12);
        uint32_t *at = long_one + 3, *end = long_one + longest;
        for (uint32_t s = 0; s < names; ++s, at += 6) at[0] = s;
        memcpy(at, (uint32_t[]){0, 0, 0, most - 6, 0, 1}, 24);
        for (uint32_t i = 6; i < most; ++i) at[i] = i % 1000;
        at += most;
        *at++ = UINT32_MAX;
        at += names;
        *at = (uint32_t)(end - at) - 1;
        while (++at < end) *at = (uint32_t)(end - at);
        for (uint32_t *word = long_one + 3; word < end; ++word) sum = sum * 31 + *word;
        expect(ask(0, long_one, longest) == 1 && head[1] == 20 && !head[2] && got[0] == sum, "a message with full entries and full settings, word for word");
    }
    memcpy(long_one, (uint32_t[]){21, 0, 2, 0, 0, 0, 2, 0, 2, 11, 12, UINT32_MAX, 0, 9}, 56);
    for (uint32_t port = 0; port < ports; ++port) {
        if (!getenv("SUM")) expect(ask(port, long_one, longest) == 1 && head[1] == 21 && !head[2] && head[3] == 2 && got[0] < 1000, "the longest message");
        refusals(port, long_one, longest + 1);
    }
    free(long_one);
}

int main(int count, char **words) {
    static uint8_t config[65536];
    const uint32_t limits[3] = {5, 64, 1000}, plain[] = {7, 0, 2, 0, 0, 0, 2, 0, 2, 11, 12};
    const uint32_t noted[] = {8, 0, 2, 0, 0, 0, 2, 0, 2, 11, 12, UINT32_MAX, 0, 1, 0, 0, 1, 0, 2, 0, 1, 0, 3, 0, 1, 1, 4};
    const uint32_t strange[] = {9, 0, 2, 0, 0, 0, 2, 0, 2, 11, 12, UINT32_MAX, 0, 9, 4};
    size_t size = 0;
    for (int i = 1; i < count; ++i)
        size += (size_t)snprintf((char *)config + size, sizeof config - size, "%s%s%s\n", words[i], i % 2 ? "" : i > 2 && !getenv("TRUSTED") ? "\nuntrusted" : "\ntrusted", !(i % 2) && getenv("TERMS") ? getenv("TERMS") : "");
    uint32_t ports = getenv("OPEN") ? (uint32_t)strtoul(getenv("OPEN"), NULL, 10) : (uint32_t)(count - 1) / 2;
    expect(size < sizeof config && !llm_open(config, size, limits, 3, said, 4096), "opens every callable");
    expect(said[1] == ports, "counts them");
    const uint32_t *offer = said + 3;
    for (uint32_t port = 0; port < ports; ++port, offer += 1 + offer[0]) expect(offer[1] == (!port || getenv("TRUSTED")), "says which is trusted");
    if (getenv("WHOLE"))
        expect(said[8] == strtoul(getenv("WHOLE"), NULL, 10) && said[9] == strtoul(getenv("STEP"), NULL, 10), "how much memory the sequences share");
    if (getenv("LONGEST")) {
        lengths(ports, strtoul(getenv("LONGEST"), NULL, 10));
        expect(!llm_close(0), "closes");
        return 0;
    }
    for (uint32_t port = 0; port < ports; ++port) {
        expect(ask(port, plain, 11) == 1 && head[0] == port && head[1] == 7 && !head[2] && head[3] == 2, "a plain call");
        uint32_t first = got[0], second = got[1];
        expect(first < 1000 && second < 1000, "its answers");
        expect(ask(port, noted, 27) == 1 && head[1] == 8 && !head[2] && head[3] >= 4, "a call with notes");
        expect(got[0] == first && got[1] == second, "the same answers beside notes");
        expect(got[2] == 3 && got[3] < 60000000, "how long it took");
        expect(ask(port, strange, 15) == 1 && head[1] == 9 && !head[2] && head[3] == 2, "a note that nobody knows");
        const uint32_t late[] = {10, 0, 1, 1, 1, 0, 1, 0, 1, 5};
        for (uint32_t k = 0; k < 20; ++k) {
            uint32_t one[10];
            memcpy(one, late, sizeof late);
            one[0] = 100 + k;
            llm_submit(port, one, 10);
        }
        uint32_t seen = 0;
        for (uint32_t k = 0; k < 20; ++k) seen += next() == 1 && head[1] >= 100 && head[1] < 120 && head[3] == 1;
        expect(seen == 20, "twenty calls in flight");
    }
    expect(!llm_close(0), "closes");
}
