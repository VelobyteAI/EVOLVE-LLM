#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <unistd.h>

int main(int argc, char **argv) {
    char name[64], line[4096];
    int pid = atoi(argv[1]), fd = (int)syscall(SYS_pidfd_open, pid, 0);
    long total = 0;
    snprintf(name, sizeof name, "/proc/%d/maps", pid);
    FILE *maps = fopen(name, "r");
    if (argc < 3 || fd < 0 || !maps) return perror("open"), 1;
    while (fgets(line, sizeof line, maps)) {
        unsigned long from, to;
        int wanted = 0;
        for (int i = 2; i < argc; ++i) wanted |= strstr(line, argv[i]) != NULL;
        if (!wanted || sscanf(line, "%lx-%lx", &from, &to) != 2) continue;
        struct iovec part = {(void *)from, to - from};
        long did = syscall(SYS_process_madvise, fd, &part, 1, 21, 0);
        if (did < 0) perror(line); else total += did;
    }
    for (int i = 2; i < argc; ++i) {
        unsigned long at;
        if (sscanf(argv[i], "@%lx", &at) != 1) continue;
        struct iovec part = {(void *)at, 4096};
        long did = syscall(SYS_process_madvise, fd, &part, 1, 21, 0);
        if (did < 0) perror(argv[i]); else total += did;
    }
    printf("%ld\n", total);
    return 0;
}
