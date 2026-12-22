#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include "callable.h"

static uint32_t (*step)(uint32_t, const uint32_t *, size_t, uint32_t *, size_t);
static uint32_t (*finish)(void);

uint32_t llm_open(const uint8_t *config, size_t size, const uint32_t *limits, size_t count,
                  uint32_t *offers, size_t offered) {
    char path[4096];
    const uint8_t *end = size ? memchr(config, '\n', size) : NULL;
    if (step || !end || end == config || (size_t)(end - config) >= sizeof path) return CALLABLE_FAILED;
    memcpy(path, config, (size_t)(end - config));
    path[end - config] = 0;
    void *library = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!library) {
        fprintf(stderr, "%s\n", dlerror());
        return CALLABLE_FAILED;
    }
    uint32_t (*open)(const uint8_t *, size_t, const uint32_t *, size_t, uint32_t *, size_t);
    *(void **)&open = dlsym(library, "callable_open");
    *(void **)&step = dlsym(library, "callable_step");
    *(void **)&finish = dlsym(library, "callable_close");
    if (open && step && finish && open(end + 1, size - (size_t)(end - config) - 1, limits, count, offers, offered) == 0) return 0;
    step = NULL;
    dlclose(library);
    return CALLABLE_FAILED;
}

uint32_t llm_step(uint32_t mode, const uint32_t *batch, size_t words, uint32_t *next, size_t count) {
    return step && words && count ? step(mode, batch, words, next, count) : CALLABLE_FAILED;
}

uint32_t llm_close(uint32_t sequences) {
    (void)sequences;
    if (!step) return CALLABLE_FAILED;
    step = NULL;
    return finish();
}
