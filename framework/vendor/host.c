#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include "callable.h"

struct callable {
    uint32_t (*open)(const uint8_t *, size_t, const uint32_t *, size_t, uint32_t *, size_t);
    uint32_t (*step)(uint32_t, const uint32_t *, size_t, uint32_t *, size_t);
    uint32_t (*close)(void);
    uint32_t offers[2];
    int ready;
};

static struct callable supplied[2];

struct text {
    const uint8_t *data;
    size_t size;
};

static struct text line(struct text *rest) {
    const uint8_t *end = rest->size ? memchr(rest->data, '\n', rest->size) : NULL;
    struct text head = {rest->data, end ? (size_t)(end - rest->data) : rest->size};
    size_t used = head.size + (end ? 1 : 0);
    rest->data += used;
    rest->size -= used;
    return head;
}

static int start(struct callable *c, struct text name, struct text config, const uint32_t *limits, size_t count) {
    char path[4096];
    if (c->ready || name.size >= sizeof path) return 0;
    memcpy(path, name.data, name.size);
    path[name.size] = 0;
    void *library = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!library) {
        fprintf(stderr, "%s\n", dlerror());
        return 0;
    }
    *(void **)&c->open = dlsym(library, "callable_open");
    *(void **)&c->step = dlsym(library, "callable_step");
    *(void **)&c->close = dlsym(library, "callable_close");
    c->ready = c->open && c->step && c->close &&
        c->open(config.data, config.size, limits, count, c->offers, 2) == 0 && c->offers[0];
    if (!c->ready) fprintf(stderr, "%s did not open\n", path);
    return c->ready;
}

uint32_t llm_close(uint32_t sequences) {
    (void)sequences;
    uint32_t status = 0;
    for (int i = 0; i < 2; ++i) {
        if (supplied[i].ready) status |= supplied[i].close();
        supplied[i].ready = 0;
    }
    return status;
}

uint32_t llm_open(const uint8_t *config, size_t size, const uint32_t *limits, size_t count,
                  uint32_t *offers, size_t offered) {
    struct text rest = {config, size};
    if (offered != 3) return CALLABLE_FAILED;
    for (int i = 0; i < 2; ++i) {
        struct text name = line(&rest), settings = line(&rest);
        if (i && !name.size) break;
        if (!start(&supplied[i], name, settings, limits, count)) {
            llm_close(0);
            return CALLABLE_FAILED;
        }
    }
    offers[0] = supplied[0].offers[0];
    offers[1] = supplied[0].offers[1];
    offers[2] = supplied[1].ready ? supplied[1].offers[1] + 1 : 0;
    return 0;
}

uint32_t llm_step(uint32_t draft, uint32_t mode, const uint32_t *batch, size_t words, uint32_t *next, size_t count) {
    struct callable *c = &supplied[draft != 0];
    return c->ready && words && count ? c->step(mode, batch, words, next, count) : CALLABLE_FAILED;
}
