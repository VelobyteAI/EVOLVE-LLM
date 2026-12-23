#include "callable.h"
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

uint32_t llm_open(const uint8_t *, size_t, const uint32_t *, size_t, uint32_t *, size_t);
uint32_t llm_submit(uint32_t, const uint32_t *, size_t);
uint32_t llm_collect(uint32_t *, size_t, uint32_t *, size_t);
uint32_t llm_close(uint32_t);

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

int main(int count, char **words) {
    static uint8_t config[65536];
    const uint32_t limits[3] = {5, 64, 1000}, plain[] = {7, 0, 2, 0, 0, 0, 2, 0, 2, 11, 12};
    const uint32_t noted[] = {8, 0, 2, 0, 0, 0, 2, 0, 2, 11, 12, UINT32_MAX, 0, 1, 0, 0, 1, 0, 2, 0, 1, 0, 3, 0, 1, 1, 4};
    const uint32_t strange[] = {9, 0, 2, 0, 0, 0, 2, 0, 2, 11, 12, UINT32_MAX, 0, 9, 4};
    size_t size = 0;
    for (int i = 1; i < count; ++i)
        size += (size_t)snprintf((char *)config + size, sizeof config - size, "%s\n%s", words[i], i % 2 ? "" : i > 2 && !getenv("TRUSTED") ? "untrusted\n" : "trusted\n");
    uint32_t ports = (uint32_t)(count - 1) / 2;
    expect(size < sizeof config && !llm_open(config, size, limits, 3, said, 4096), "opens every callable");
    expect(said[1] == ports, "counts them");
    const uint32_t *offer = said + 3;
    for (uint32_t port = 0; port < ports; ++port, offer += 1 + offer[0]) expect(offer[1] == (!port || getenv("TRUSTED")), "says which is trusted");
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
