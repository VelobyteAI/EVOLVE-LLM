#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <unistd.h>
static double now(void) { struct timeval t; gettimeofday(&t, 0); return t.tv_sec + t.tv_usec / 1e6; }
int main(int n, char **a) {
    const char *label = 0; int from = 1;
    if (n > 3 && !strcmp(a[1], "-l")) { label = a[2]; from = 3; }
    double t = now(); pid_t p = fork();
    if (!p) { execvp(a[from], a + from); _exit(127); }
    int s; struct rusage u; while (wait4(p, &s, 0, &u) < 0) {}
    double e = now(); char line[512], crate[128] = "-";
    for (int i = from; i + 1 < n; i++) if (!strcmp(a[i], "--crate-name")) snprintf(crate, sizeof crate, "%s", a[i + 1]);
    const char *base = strrchr(a[from], '/'); base = base ? base + 1 : a[from];
    int k = snprintf(line, sizeof line, "%.3f %.3f %.2f %.2f %ld %s:%s %s\n", t, e, u.ru_utime.tv_sec + u.ru_utime.tv_usec / 1e6, u.ru_stime.tv_sec + u.ru_stime.tv_usec / 1e6, u.ru_maxrss, base, label ? label : (n > from + 1 && a[from + 1][0] != '-' ? a[from + 1] : ""), crate);
    char *f = getenv("TIMED"); if (f) { int d = open(f, O_WRONLY | O_APPEND | O_CREAT, 0644); if (d >= 0) { if (write(d, line, k) < 0) {} close(d); } }
    return WIFEXITED(s) ? WEXITSTATUS(s) : 128 + WTERMSIG(s);
}
