#define FUSE_USE_VERSION 31
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <fuse3/fuse.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static const char *base, *control;
static const char *at(const char *p, char *b) { snprintf(b, 4096, "%s%s", base, p); return b; }
static int attr(const char *p, struct stat *s, struct fuse_file_info *f) { char b[4096]; (void)f; return lstat(at(p, b), s) ? -errno : 0; }
static int list(const char *p, void *buf, fuse_fill_dir_t fill, off_t o, struct fuse_file_info *f, enum fuse_readdir_flags g) {
    char b[4096]; (void)o; (void)f; (void)g;
    DIR *d = opendir(at(p, b));
    if (!d) return -errno;
    for (struct dirent *e; (e = readdir(d));) fill(buf, e->d_name, NULL, 0, 0);
    closedir(d);
    return 0;
}
static int open_(const char *p, struct fuse_file_info *f) { char b[4096]; int fd = open(at(p, b), O_RDONLY); if (fd < 0) return -errno; f->fh = (uint64_t)fd; f->keep_cache = 1; return 0; }
static int read_(const char *p, char *buf, size_t n, off_t o, struct fuse_file_info *f) {
    (void)p;
    int ms = 0;
    FILE *c = fopen(control, "r");
    if (c) { if (fscanf(c, "%d", &ms) != 1) ms = 0; fclose(c); }
    if (ms) {
        usleep((useconds_t)ms * 1000);
        FILE *log = fopen("/tmp/slow.log", "a");
        if (log) { fprintf(log, "%ld %zu\n", (long)o, n); fclose(log); }
    }
    ssize_t got = pread((int)f->fh, buf, n, o);
    return got < 0 ? -errno : (int)got;
}
static int release_(const char *p, struct fuse_file_info *f) { (void)p; close((int)f->fh); return 0; }
static const struct fuse_operations ops = {.getattr = attr, .readdir = list, .open = open_, .read = read_, .release = release_};
int main(int argc, char **argv) { base = getenv("BASE"); control = getenv("CONTROL"); return fuse_main(argc, argv, &ops, NULL); }
