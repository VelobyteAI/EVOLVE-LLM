#define _GNU_SOURCE
#include "channel.h"
#include "runner.h"
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

enum { ports = 2, patience = 10000, nothing = 0, answered = 1, over = 2 };

static struct {
    pid_t pid;
    struct channel channel;
} port[ports];

static int wake = -1;
static uint32_t turn;

struct text {
    const uint8_t *data;
    size_t size;
};

static struct text next_line(struct text *rest) {
    const uint8_t *end = rest->size ? memchr(rest->data, '\n', rest->size) : NULL;
    struct text head = {rest->data, end ? (size_t)(end - rest->data) : rest->size};
    size_t used = head.size + (end ? 1 : 0);
    rest->data += used;
    rest->size -= used;
    return head;
}

static int start(int i, struct text name, struct text config, const uint32_t *limits, size_t count) {
    char path[4096];
    int pair[2];
    if (name.size >= sizeof path || socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, pair)) return 0;
    memcpy(path, name.data, name.size);
    path[name.size] = 0;
    pid_t pid = fork();
    if (!pid) {
        int none = open("/dev/null", O_RDONLY);
        setpgid(0, 0);
        if (none < 0 || dup2(none, 0) < 0 || dup2(2, 1) < 0 || (pair[1] != 3 && dup3(pair[1], 3, O_CLOEXEC) < 0)) _exit(1);
        closefrom(4);
        run(path, config.data, config.size, limits, count, 3);
    }
    close(pair[1]);
    if (pid < 0) {
        close(pair[0]);
        return 0;
    }
    port[i].pid = pid;
    channel_open(&port[i].channel, pair[0], wake);
    return 1;
}

static int ready(int i, uint32_t *offers) {
    uint32_t head[4];
    size_t got = 0;
    while (got < sizeof head) {
        ssize_t count = recv(port[i].channel.line, (char *)head + got, sizeof head - got, 0);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) return 0;
        got += (size_t)count;
    }
    memcpy(offers, head + 1, 12);
    return !head[0];
}

static void stop(int i, int grace) {
    if (port[i].pid <= 0) return;
    close(port[i].channel.line);
    channel_close(&port[i].channel);
    int watch = grace ? (int)syscall(SYS_pidfd_open, port[i].pid, 0) : -1;
    if (watch >= 0) {
        struct pollfd event = {watch, POLLIN, 0};
        while (poll(&event, 1, grace) < 0 && errno == EINTR) {}
        close(watch);
    }
    kill(-port[i].pid, SIGKILL);
    kill(port[i].pid, SIGKILL);
    while (waitpid(port[i].pid, NULL, 0) < 0 && errno == EINTR) {}
    port[i].pid = 0;
}

uint32_t llm_close(uint32_t count) {
    (void)count;
    for (int i = 0; i < ports; ++i) stop(i, patience);
    if (wake >= 0) close(wake);
    wake = -1;
    return 0;
}

uint32_t llm_open(const uint8_t *config, size_t size, const uint32_t *limits, size_t count, uint32_t *offers, size_t offered) {
    struct text rest = {config, size};
    int used = 0;
    if (offered != 1 + 3 * ports || wake >= 0 || (wake = epoll_create1(EPOLL_CLOEXEC)) < 0) return 1;
    memset(offers, 0, 4 * offered);
    offers[0] = (uint32_t)wake;
    for (; used < ports; ++used) {
        struct text name = next_line(&rest), settings = next_line(&rest);
        if (used && !name.size) break;
        if (!start(used, name, settings, limits, count)) goto failed;
    }
    for (int i = 0; i < used; ++i)
        if (!ready(i, offers + 1 + 3 * i)) goto failed;
    return 0;
failed:
    for (int i = 0; i < ports; ++i) stop(i, 0);
    llm_close(0);
    return 1;
}

uint32_t llm_submit(uint32_t to, const uint32_t *work, size_t words) {
    if (to >= ports || port[to].pid <= 0 || words > 3 + widest) return 1;
    uint32_t size = (uint32_t)words;
    channel_put(&port[to].channel, &size, 1);
    channel_put(&port[to].channel, work, words);
    channel_move(&port[to].channel);
    return 0;
}

uint32_t llm_collect(uint32_t *head, size_t heads, uint32_t *answers, size_t room) {
    if (heads != 4) return nothing;
    for (uint32_t tried = 0; tried < ports; ++tried) {
        uint32_t i = turn++ % ports, frame[3];
        struct channel *c = &port[i].channel;
        if (port[i].pid <= 0) continue;
        channel_move(c);
        head[0] = i;
        int full = channel_has(c, 3);
        if (full) channel_peek(c, frame, 3);
        if (full && frame[2] <= room && channel_has(c, 3 + (size_t)frame[2])) {
            channel_take(c, head + 1, 3);
            channel_take(c, answers, frame[2]);
            return answered;
        }
        if (c->closed || (full && frame[2] > room)) {
            stop((int)i, 0);
            return over;
        }
    }
    return nothing;
}
