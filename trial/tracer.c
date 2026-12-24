#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ptrace.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <time.h>

struct point { uint64_t at; long old; int name; } points[256];
struct open { int name; uint64_t back, stack; double since, dead; } stack[4096];
struct seen { int name; double at, took; } *all;
static size_t count, depth, found, room;
static int pid, asked;
static double dead;
static volatile sig_atomic_t over;

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec * 1e3 + (double)t.tv_nsec / 1e6;
}
static void fail(const char *what) { perror(what); exit(1); }
static void set(struct point *p, int on) {
    errno = 0;
    long word = ptrace(PTRACE_PEEKTEXT, pid, p->at, 0);
    if (errno) fail("peek");
    word = (word & ~0xffL) | (on ? 0xcc : p->old & 0xff);
    if (ptrace(PTRACE_POKETEXT, pid, p->at, word)) fail("poke");
}
static struct point *point(uint64_t at) {
    for (size_t i = 0; i < count; ++i) if (points[i].at == at) return points + i;
    return NULL;
}
static struct point *add(uint64_t at, int name) {
    struct point *p = point(at);
    if (p) { if (name >= 0) p->name = name; return p; }
    if (count == 256) { fprintf(stderr, "too many places\n"); exit(1); }
    p = points + count;
    errno = 0;
    *p = (struct point){at, ptrace(PTRACE_PEEKTEXT, pid, at, 0), name};
    if (errno) fail("peek");
    ++count;
    return p;
}
static void stop(int s) { (void)s; over = 1; if (!asked) { asked = 1; kill(pid, SIGSTOP); } }

int main(int argc, char **argv) {
    pid = atoi(argv[1]);
    int status;
    if (ptrace(PTRACE_ATTACH, pid, 0, 0)) fail("attach");
    waitpid(pid, &status, __WALL);
    for (int i = 2; i < argc; ++i) set(add(strtoull(argv[i], NULL, 16), i - 2), 1);
    struct sigaction act = {.sa_handler = stop};
    sigaction(SIGINT, &act, NULL);
    fprintf(stderr, "attached\n");
    ptrace(PTRACE_CONT, pid, 0, 0);
    for (;;) {
        if (waitpid(pid, &status, __WALL) < 0) { if (errno == EINTR) continue; fail("wait"); }
        double here = now();
        if (!WIFSTOPPED(status)) { fprintf(stderr, "the program ended\n"); return 1; }
        int sig = WSTOPSIG(status);
        if (sig == SIGSTOP && over) break;
        if (sig != SIGTRAP) { ptrace(PTRACE_CONT, pid, 0, sig); continue; }
        struct user_regs_struct regs;
        ptrace(PTRACE_GETREGS, pid, 0, &regs);
        struct point *p = point(regs.rip - 1);
        if (!p) { fprintf(stderr, "a strange stop\n"); return 1; }
        while (depth && regs.rsp > stack[depth - 1].stack && !(p->at == stack[depth - 1].back && regs.rsp == stack[depth - 1].stack + 8)) --depth;
        if (depth && p->at == stack[depth - 1].back && regs.rsp == stack[depth - 1].stack + 8) {
            struct open o = stack[--depth];
            if (found == room) all = realloc(all, (room = 2 * room + 1024) * sizeof *all);
            all[found++] = (struct seen){o.name, o.since, here - o.since - (dead - o.dead)};
        }
        int enters = p->name;
        regs.rip = p->at;
        ptrace(PTRACE_SETREGS, pid, 0, &regs);
        if (enters >= 0 && depth < 4096) {
            uint64_t back = (uint64_t)ptrace(PTRACE_PEEKDATA, pid, regs.rsp, 0);
            if (!point(back)) set(add(back, -1), 1);
            stack[depth++] = (struct open){enters, back, regs.rsp, 0, 0};
        }
        p = point(regs.rip);
        set(p, 0);
        ptrace(PTRACE_SINGLESTEP, pid, 0, 0);
        while (waitpid(pid, &status, __WALL) < 0 && errno == EINTR) {}
        int more = WIFSTOPPED(status) ? WSTOPSIG(status) : 0;
        set(p, 1);
        double gone = now();
        dead += gone - here;
        if (enters >= 0 && depth) { stack[depth - 1].since = gone; stack[depth - 1].dead = dead; }
        if (more == SIGSTOP && over) break;
        ptrace(PTRACE_CONT, pid, 0, more == SIGTRAP ? 0 : more);
    }
    for (size_t i = 0; i < count; ++i) set(points + i, 0);
    ptrace(PTRACE_DETACH, pid, 0, 0);
    for (size_t i = 0; i < found; ++i) printf("%d %.6f %.6f\n", all[i].name, all[i].at / 1e3, all[i].took);
    return 0;
}
