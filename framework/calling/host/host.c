#define _GNU_SOURCE
#include "channel.h"
#include "runner.h"
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum { patience = 10000, nothing = 0, answered = 1, over = 2, names = 1 << 16 };

static struct port {
    pid_t pid;
    uint32_t trusted, optional, seconds, line, late;
    struct channel channel;
    struct store refused;
    uint8_t unknown[names];
} *port;

static uint32_t ports;

static int wake = -1;
static uint32_t turn;
static struct timespec began;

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

static int terms(struct text line, struct port *p) {
    char text[64], trust[10] = "", need[9] = "required", more;
    snprintf(text, sizeof text, "%.*s", (int)line.size, (const char *)line.data);
    int words = sscanf(text, "%9s %8s %6u %c", trust, need, &p->seconds, &more);
    p->trusted = !strcmp(trust, "trusted");
    p->optional = !strcmp(need, "optional");
    return (words == 1 || words == 3) && (p->trusted || !strcmp(trust, "untrusted")) && (p->optional || !strcmp(need, "required"));
}

static int start(uint32_t i, struct text name, struct text config, const uint32_t *limits, size_t count) {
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

static int left(uint32_t i) {
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    int64_t more = 1000 * (int64_t)(began.tv_sec + port[i].seconds - now.tv_sec) + (began.tv_nsec - now.tv_nsec) / 1000000;
    return !port[i].seconds ? -1 : more > 0 ? (int)more : 0;
}

static int get(uint32_t i, void *data, size_t bytes) {
    for (char *at = data; bytes;) {
        int some = poll(&(struct pollfd){port[i].channel.line, POLLIN, 0}, 1, left(i));
        if (some < 0 && errno == EINTR) continue;
        port[i].late = !some;
        if (some <= 0) return 0;
        ssize_t count = recv(port[i].channel.line, at, bytes, 0);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) return 0;
        at += count;
        bytes -= (size_t)count;
    }
    return 1;
}

static size_t ready(uint32_t i, uint32_t *said, size_t room) {
    uint32_t head[2];
    if (room < 2 || !get(i, head, sizeof head) || head[0] || head[1] > facts || head[1] > room - 2) return 0;
    said[0] = 1 + head[1];
    said[1] = port[i].trusted;
    return get(i, said + 2, 4 * (size_t)head[1]) ? 2 + (size_t)head[1] : 0;
}

static void tell(uint32_t i, struct text name, const uint32_t *said) {
    const uint32_t *offer = said + 2;
    fprintf(stderr, "callable %u: %.*s, from line %u, %s, %u sequences, draws up to %u tokens, %s name answers early, ", i, (int)name.size,
            (const char *)name.data, port[i].line, said[1] ? "trusted" : "untrusted", offer[offer_sequences], offer[offer_draw], offer[offer_later] ? "can" : "can't");
    if (offer[offer_whole]) fprintf(stderr, "memory for %u tokens in steps of %u, ", offer[offer_whole], offer[offer_step]);
    const uint32_t *menu = offer + offer_menu, *store = menu + offer[offer_bytes], *end = said + 1 + said[0];
    fputs(offer[offer_bytes] ? "settings " : "no settings, ", stderr);
    while (menu < store) fputc((int)*menu++, stderr);
    if (offer[offer_bytes]) fputs(", ", stderr);
    if (end - store < 3) fputs("no stores", stderr);
    for (int more = 0; end - store >= 3; store += 3, more = 1)
        fprintf(stderr, "%sstore %u with %u places%s", more ? ", " : "", store[0], store[1], store[2] ? " that last" : "");
    fputc('\n', stderr);
}

static int alike(const uint32_t *one, uint32_t i, const uint32_t *other, uint32_t j) {
    const uint32_t *offers[2] = {one + 2, other + 2};
    uint32_t settings[2], bytes[2], at = 0;
    for (int k = 0; k < 2; ++k) {
        settings[k] = offers[k][offer_settings];
        bytes[k] = offers[k][offer_bytes];
    }
    while (at < bytes[0] && at < bytes[1] && offers[0][offer_menu + at] == offers[1][offer_menu + at]) ++at;
    if (settings[0] == settings[1] && at == bytes[0] && at == bytes[1]) return 1;
    fprintf(stderr, "callables %u and %u are both trusted, but ", i, j);
    if (settings[0] != settings[1]) {
        fprintf(stderr, "one takes up to %u words of settings and the other %u\n", settings[0], settings[1]);
        return 0;
    }
    fprintf(stderr, "their menus differ from byte %u on: ", at);
    for (int k = 0; k < 2; ++k) {
        if (at >= bytes[k]) fputs("nothing", stderr);
        for (uint32_t c = at; c < bytes[k] && c < at + 60; ++c) fputc((int)offers[k][offer_menu + c], stderr);
        fputs(k ? "\n" : " and ", stderr);
    }
    return 0;
}

static void end_children(pid_t pid) {
    char path[64];
    snprintf(path, sizeof path, "/proc/%d/task/%d/children", (int)pid, (int)pid);
    kill(pid, SIGSTOP);
    FILE *file = fopen(path, "r");
    for (int child; file && fscanf(file, "%d", &child) == 1;)
        if (kill(-child, SIGKILL)) kill(child, SIGKILL);
    if (file) fclose(file);
}

static void stop(uint32_t i, int grace) {
    if (port[i].pid <= 0) return;
    close(port[i].channel.line);
    channel_close(&port[i].channel);
    free(port[i].refused.data);
    memset(&port[i].refused, 0, sizeof port[i].refused);
    int watch = grace ? (int)syscall(SYS_pidfd_open, port[i].pid, 0) : -1;
    if (watch >= 0) {
        struct pollfd event = {watch, POLLIN, 0};
        while (poll(&event, 1, grace) < 0 && errno == EINTR) {}
        close(watch);
    }
    end_children(port[i].pid);
    kill(-port[i].pid, SIGKILL);
    kill(port[i].pid, SIGKILL);
    while (waitpid(port[i].pid, NULL, 0) < 0 && errno == EINTR) {}
    port[i].pid = 0;
}

uint32_t llm_close(uint32_t count) {
    (void)count;
    for (uint32_t i = 0; i < ports; ++i) stop(i, patience);
    free(port);
    port = NULL;
    ports = 0;
    if (wake >= 0) close(wake);
    wake = -1;
    return 0;
}

uint32_t llm_open(const uint8_t *config, size_t size, const uint32_t *limits, size_t count, uint32_t *said, size_t room) {
    struct text rest = {config, size};
    size_t used = 3;
    uint32_t first = 0;
    const uint32_t *menu = NULL;
    if (room < used || port || (wake = epoll_create1(EPOLL_CLOEXEC)) < 0) return 1;
    clock_gettime(CLOCK_MONOTONIC, &began);
    for (uint32_t line = 1;; line += 3) {
        struct text name = next_line(&rest), settings = next_line(&rest), trust = next_line(&rest);
        if (!name.size) break;
        struct port *more = realloc(port, (ports + 1) * sizeof *port);
        if (!more) goto failed;
        port = more;
        memset(port + ports, 0, sizeof *port);
        port[ports].line = line;
        if (!terms(trust, port + ports)) {
            fprintf(stderr, "line %u of callable.conf has to be trusted or untrusted, and behind it nothing, or optional or required and a number of seconds: %.*s\n", line + 2,
                    (int)trust.size, (const char *)trust.data);
            goto failed;
        }
        if (!start(ports, name, settings, limits, count)) goto failed;
        ++ports;
    }
    said[0] = (uint32_t)wake;
    rest = (struct text){config, size};
    if (getentropy(said + 2, sizeof *said)) goto failed;
    for (uint32_t i = 0; i < ports;) {
        size_t more = ready(i, said + used, room - used);
        struct text name = next_line(&rest);
        next_line(&rest);
        next_line(&rest);
        if (!more) {
            fprintf(stderr, "line %u of callable.conf: %.*s did not open%s", port[i].line, (int)name.size, (const char *)name.data, port[i].late ? " in time" : "");
            fprintf(stderr, port[i].optional ? ". It is optional, so the worker does without it. The next to open, if any, is callable %u\n" : ", and callable %u is not optional\n", i);
            if (!port[i].optional) goto failed;
            stop(i, 0);
            memmove(port + i, port + i + 1, (--ports - i) * sizeof *port);
            continue;
        }
        tell(i, name, said + used);
        if (port[i].trusted && menu && !alike(menu, first, said + used, i)) goto failed;
        if (port[i].trusted && !menu) {
            menu = said + used;
            first = i;
        }
        used += more;
        ++i;
    }
    said[1] = ports;
    if (ports) return 0;
failed:
    for (uint32_t i = 0; i < ports; ++i) stop(i, 0);
    llm_close(0);
    return 1;
}

static int lawful(uint32_t to, const uint32_t *work, size_t words) {
    uint8_t *unknown = port[to].unknown;
    int fine = words > 3 && words <= longest && work[2] <= widest;
    if (!fine)
        fprintf(stderr, "callable %u: a message of %zu words that wants %u answers is refused, so its requests fail; at most %d and %d are allowed\n",
                to, words, words > 2 ? work[2] : 0, longest, widest);
    const uint32_t *end = work + words, *batch = words > 3 ? work + 3 : end;
    size_t size;
    for (const uint32_t *entry = batch; (size = entry_words(entry, (size_t)(end - entry))); entry += size)
        if (entry[2] && entry[1] < names && unknown[entry[1]]) fine = 0;
    for (const uint32_t *entry = batch; (size = entry_words(entry, (size_t)(end - entry))); entry += size)
        if (entry[0] < names) unknown[entry[0]] = !fine;
    return fine;
}

uint32_t llm_submit(uint32_t to, const uint32_t *work, size_t words) {
    if (to >= ports || port[to].pid <= 0 || !words) return 1;
    if (!lawful(to, work, words)) {
        uint8_t *ticket = store_room(&port[to].refused, sizeof *work);
        if (!ticket) return 1;
        memcpy(ticket, work, sizeof *work);
        port[to].refused.size += sizeof *work;
        return 0;
    }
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
        if (port[i].refused.size) {
            memcpy(head + 1, port[i].refused.data, sizeof *head);
            store_drop(&port[i].refused, sizeof *head);
            head[2] = CALLABLE_FAILED;
            head[3] = 0;
            return answered;
        }
        int full = channel_has(c, 3);
        if (full) channel_peek(c, frame, 3);
        if (full && frame[2] <= room && channel_has(c, 3 + (size_t)frame[2])) {
            channel_take(c, head + 1, 3);
            channel_take(c, answers, frame[2]);
            return answered;
        }
        if (c->closed || (full && frame[2] > room)) {
            if (full && frame[2] > room) fprintf(stderr, "callable %u is given up: it handed back %u words where at most %zu fit\n", i, frame[2], room);
            stop((int)i, 0);
            return over;
        }
    }
    return nothing;
}
