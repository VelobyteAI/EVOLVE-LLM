#pragma once
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/epoll.h>
#include <sys/socket.h>

struct store {
    uint8_t *data;
    size_t size, room;
};

struct channel {
    int line, watch, closed;
    struct store out, in;
};

static inline uint8_t *store_room(struct store *s, size_t more) {
    if (s->room - s->size < more) {
        size_t room = 2 * s->size + more;
        uint8_t *data = (uint8_t *)realloc(s->data, room);
        if (!data) return NULL;
        s->data = data;
        s->room = room;
    }
    return s->data + s->size;
}

static inline void store_drop(struct store *s, size_t count) {
    s->size -= count;
    if (s->size) memmove(s->data, s->data + count, s->size);
}

static inline void channel_listen(struct channel *c, int how) {
    struct epoll_event event;
    memset(&event, 0, sizeof event);
    event.events = EPOLLIN | (c->out.size ? (uint32_t)EPOLLOUT : 0);
    if (epoll_ctl(c->watch, how, c->line, &event)) c->closed = 1;
}

static inline void channel_open(struct channel *c, int line, int watch) {
    memset(c, 0, sizeof *c);
    c->line = line;
    c->watch = watch;
    channel_listen(c, EPOLL_CTL_ADD);
}

static inline void channel_move(struct channel *c) {
    size_t had = c->out.size, sent = 0;
    while (!c->closed && sent < c->out.size) {
        ssize_t count = send(c->line, c->out.data + sent, c->out.size - sent, MSG_DONTWAIT | MSG_NOSIGNAL);
        if (count > 0) sent += (size_t)count;
        else if (count < 0 && errno == EAGAIN) break;
        else if (!(count < 0 && errno == EINTR)) c->closed = 1;
    }
    if (sent) store_drop(&c->out, sent);
    while (!c->closed) {
        uint8_t *at = store_room(&c->in, 65536);
        ssize_t count = at ? recv(c->line, at, 65536, MSG_DONTWAIT) : 0;
        if (count > 0) c->in.size += (size_t)count;
        else if (count < 0 && errno == EAGAIN) break;
        else if (!(count < 0 && errno == EINTR)) c->closed = 1;
    }
    if (!c->closed && !had != !c->out.size) channel_listen(c, EPOLL_CTL_MOD);
}

static inline void channel_put(struct channel *c, const uint32_t *words, size_t count) {
    uint8_t *at = c->closed ? NULL : store_room(&c->out, 4 * count);
    if (!at) {
        c->closed = 1;
        return;
    }
    memcpy(at, words, 4 * count);
    if (!c->out.size) {
        c->out.size = 4 * count;
        channel_listen(c, EPOLL_CTL_MOD);
        return;
    }
    c->out.size += 4 * count;
}

static inline int channel_has(const struct channel *c, size_t words) {
    return c->in.size / 4 >= words;
}

static inline void channel_take(struct channel *c, uint32_t *words, size_t count) {
    if (count) memcpy(words, c->in.data, 4 * count);
    store_drop(&c->in, 4 * count);
}

static inline void channel_peek(const struct channel *c, uint32_t *words, size_t count) {
    memcpy(words, c->in.data, 4 * count);
}

static inline void channel_close(struct channel *c) {
    free(c->out.data);
    free(c->in.data);
    memset(c, 0, sizeof *c);
    c->closed = 1;
}
