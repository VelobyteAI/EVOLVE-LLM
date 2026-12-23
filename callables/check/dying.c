#include "callable.h"
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/prctl.h>
#include <unistd.h>

enum { header = 6, most = 64, longest = 256, widest = 1 << 20 };

static uint32_t limit[4], held[most][longest], known[most][longest + 1], sizes[most];
static uint32_t old_held[most][longest], old_known[most][longest + 1], old_sizes[most];
static uint32_t batch[CALLABLE_WORDS], reply[widest];
static const char *fault;
static uint32_t when, calls;
static int life;

static int is(const char *name) {
    return !strcmp(fault, name);
}

static void get(void *data, size_t bytes) {
    for (char *at = data; bytes;) {
        ssize_t count = read(0, at, bytes);
        if (count <= 0) exit(0);
        at += count;
        bytes -= (size_t)count;
    }
}

static void spoil(void) {
    for (uint32_t s = 0; s < most; ++s)
        for (uint32_t i = 0; i < longest; ++i) held[s][i] ^= 1;
}

static void put(const uint32_t *words, size_t count) {
    if (write(0, words, 4 * count) < 0) exit(1);
}

static void die(int how) {
    if (is("orphan") && !fork()) {
        sleep(7654);
        _exit(0);
    }
    prctl(PR_SET_DUMPABLE, 0);
    if (how) kill(getpid(), how);
    _exit(7);
}

static uint32_t choose(const uint32_t *text, uint32_t size, uint32_t setting) {
    uint32_t value = 2166136261u ^ setting;
    for (uint32_t i = 0; i < size; ++i) value = (value ^ text[i]) * 16777619u;
    return (value ^ value >> 15) % limit[2];
}

static int carry_out(const uint32_t *entry, uint32_t setting, uint32_t *out) {
    uint32_t sequence = entry[0], source = entry[1], keep = entry[2], count = entry[3], draw = entry[4], want = entry[5];
    uint32_t total = count + draw;
    if (sequence >= limit[0]) return 0;
    if (sequence == when && is("seat")) return -1;
    if (sequence == when && is("vacant")) return 0;
    uint32_t *text = held[sequence], *choices = known[sequence];
    sizes[sequence] = 0;
    if (source >= limit[0] || keep > old_sizes[source] || keep + total > limit[1] || want > total || (draw ? want <= draw : !want)) return 0;
    memcpy(text, old_held[source], 4 * keep);
    memcpy(choices, old_known[source], 4 * (keep + 1));
    for (uint32_t i = 0; i < total; ++i) {
        uint32_t token = i < count ? entry[header + i] : choices[keep + i];
        if (token >= CALLABLE_LATER) token = token - CALLABLE_LATER <= old_sizes[source] ? old_known[source][token - CALLABLE_LATER] : CALLABLE_FAILED;
        if (token >= limit[2]) return 0;
        text[keep + i] = token;
        choices[keep + i + 1] = i + want < total ? CALLABLE_FAILED : choose(text, keep + i + 1, setting);
    }
    for (uint32_t i = 0; i < keep + total; ++i) {
        if (text[i] % 397 != when) continue;
        if (is("token")) die(SIGSEGV);
        if (is("refuse")) return 0;
        if (is("raise")) return -1;
    }
    memcpy(out, choices + keep + total - want + 1, 4 * want);
    sizes[sequence] = keep + total;
    return 1;
}

static uint32_t setting_of(uint32_t at, uint32_t words, size_t entry) {
    while (at < words && batch[at] != UINT32_MAX) at += header + batch[at + 3];
    if (at >= words) return 0;
    for (++at; entry; --entry) at += 1 + batch[at];
    if (at >= words || batch[at] >= words - at) exit(9);
    uint32_t value = 0;
    for (uint32_t i = 1; i <= batch[at]; ++i) value = value * 31 + batch[at + i];
    return value;
}

static int raises(uint32_t call, size_t entries) {
    if (is("large")) return entries > when;
    if (is("stuck") || is("gasp")) return life == 1 && call >= when;
    return is("dumb") || (is("once") && call == when);
}

static size_t step(uint32_t words) {
    size_t answers = 0, entry = 0;
    int bad = 0;
    memcpy(old_held, held, sizeof held);
    memcpy(old_known, known, sizeof known);
    memcpy(old_sizes, sizes, sizeof sizes);
    for (uint32_t at = 0; at < words && batch[at] != UINT32_MAX; at += header + batch[at + 3]) {
        uint32_t *out = reply + 2 + answers;
        int good = carry_out(batch + at, setting_of(0, words, entry++), out);
        if (!good) memset(out, 255, 4 * (size_t)batch[at + 5]);
        bad |= good < 0;
        answers += batch[at + 5];
    }
    if (bad || raises(++calls, entry)) {
        if (is("gasp") && words == header + 1 && !batch[header]) die(0);
        spoil();
        reply[0] = 1;
        reply[1] = 0;
        return 2;
    }
    reply[0] = 0;
    reply[1] = (uint32_t)answers;
    return 2 + answers;
}

static void live(const char *folder) {
    char path[4096];
    snprintf(path, sizeof path, "%s/%d", folder, (int)getppid());
    int lives = open(path, O_RDWR | O_CREAT | O_APPEND, 0600), alone = open(strcat(path, ".alone"), O_RDWR | O_CREAT, 0600);
    if (lives < 0 || alone < 0 || flock(alone, LOCK_EX | LOCK_NB) || write(lives, "x", 1) != 1) _exit(3);
    life = (int)lseek(lives, 0, SEEK_END);
}

int main(int count, char **args) {
    if (count != 4) return 2;
    fault = args[2];
    when = (uint32_t)atoi(args[3]);
    live(args[1]);
    get(limit, sizeof limit);
    if (limit[0] > most || limit[1] > longest || limit[3] > sizeof batch) return 1;
    get(batch, limit[3]);
    for (uint32_t s = 0; s < most; ++s) known[s][0] = CALLABLE_FAILED;
    if (is("starts") && life > 1 && life <= (int)when + 1) return 4;
    if (is("slow") && life > 1) sleep(7654);
    const char *menu = is("menu") && life > 1 ? "{\"send\": \"number\"}" : "{\"seed\": \"number\"}";
    uint32_t size = (uint32_t)strlen(menu);
    int lives = is("none") || is("seat") || is("vacant") || is("token") || is("refuse") || is("raise") || is("large") || is("stuck") || is("gasp") || is("once") || is("dumb");
    put((uint32_t[]){0, 6 + size, 1, is("other") && life > 1 ? 3 : 4, 1, limit[0], 1, size}, 8);
    for (uint32_t i = 0; i < size; ++i) put((uint32_t[]){(uint8_t)menu[i]}, 1);
    for (uint32_t call = 1;; ++call) {
        uint32_t head[2];
        get(head, sizeof head);
        if (head[1] > CALLABLE_WORDS) return 1;
        get(batch, 4 * (size_t)head[1]);
        int now = !lives && call == when && (life == 1 || is("always"));
        if (now && !is("half") && !is("after")) die(is("killed") ? SIGKILL : 0);
        size_t words = step(head[1]);
        if (now && is("half")) {
            put(reply, words / 2 + 1);
            die(0);
        }
        put(reply, words);
        if (now) die(0);
    }
}
