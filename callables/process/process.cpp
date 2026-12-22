#include "callable.h"
#include <cerrno>
#include <csignal>
#include <cstring>
#include <poll.h>
#include <spawn.h>
#include <string>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include <vector>

extern char **environ;

namespace {
constexpr int patience = 10000;
constexpr size_t header = 5;

struct Reader {
    const char *at;
    const char *end;

    void space() { while (at < end && *at && strchr(" \t\r\n", *at)) ++at; }

    bool take(char wanted) {
        space();
        if (at >= end || *at != wanted) return false;
        ++at;
        return true;
    }

    bool unicode(std::string &out) {
        if (end - at < 4) return false;
        unsigned code = 0;
        for (int i = 0; i < 4; ++i) {
            const char *digits = "0123456789abcdef";
            const char *found = *at >= '0' ? strchr(digits, *at | 32) : nullptr;
            if (!found || !*found) return false;
            ++at;
            code = code * 16 + static_cast<unsigned>(found - digits);
        }
        if (!code || (code >= 0xd800 && code < 0xe000)) return false;
        if (code < 0x80) {
            out += static_cast<char>(code);
        } else if (code < 0x800) {
            out += static_cast<char>(0xc0 | code >> 6);
            out += static_cast<char>(0x80 | (code & 63));
        } else {
            out += static_cast<char>(0xe0 | code >> 12);
            out += static_cast<char>(0x80 | (code >> 6 & 63));
            out += static_cast<char>(0x80 | (code & 63));
        }
        return true;
    }

    bool string(std::string &out) {
        if (!take('"')) return false;
        while (at < end && *at != '"') {
            if (!*at) return false;
            if (*at != '\\') {
                out += *at++;
                continue;
            }
            if (++at >= end || !*at) return false;
            char mark = *at++;
            const char *names = "\"\\/bfnrt";
            if (mark == 'u') {
                if (!unicode(out)) return false;
            } else if (auto found = strchr(names, mark)) {
                out += "\"\\/\b\f\n\r\t"[found - names];
            } else {
                return false;
            }
        }
        if (at >= end) return false;
        ++at;
        return true;
    }

    bool skip(int depth) {
        space();
        if (at >= end || !depth) return false;
        std::string ignored;
        if (*at == '"') return string(ignored);
        if (*at == '{' || *at == '[') {
            bool object = *at++ == '{';
            char close = object ? '}' : ']';
            if (take(close)) return true;
            do {
                if (object && (!string(ignored) || !take(':'))) return false;
                if (!skip(depth - 1)) return false;
            } while (take(','));
            return take(close);
        }
        auto start = at;
        while (at < end && *at && !strchr(",]} \t\r\n", *at)) ++at;
        return at > start;
    }

    bool command(std::vector<std::string> &out) {
        if (!take('{')) return false;
        do {
            std::string key;
            if (!string(key) || !take(':')) return false;
            if (key != "command") {
                if (!skip(64)) return false;
                continue;
            }
            if (!out.empty() || !take('[')) return false;
            do {
                out.emplace_back();
                if (!string(out.back())) return false;
            } while (take(','));
            if (!take(']')) return false;
        } while (take(','));
        if (!take('}')) return false;
        space();
        return at == end && !out.empty();
    }
};

struct Child {
    pid_t pid = -1;
    int line = -1;
    int watch = -1;

    bool start(std::vector<std::string> &command) {
        int pair[2];
        if (socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, pair)) return false;
        line = pair[0];
        std::vector<char *> words;
        for (auto &word : command) words.push_back(word.data());
        words.push_back(nullptr);
        posix_spawn_file_actions_t files;
        posix_spawnattr_t traits;
        sigset_t none, all;
        sigemptyset(&none);
        sigfillset(&all);
        posix_spawn_file_actions_init(&files);
        posix_spawnattr_init(&traits);
        bool ready = !posix_spawn_file_actions_adddup2(&files, pair[1], 0) &&
            !posix_spawn_file_actions_adddup2(&files, 2, 1) &&
            !posix_spawn_file_actions_addclosefrom_np(&files, 3) &&
            !posix_spawnattr_setpgroup(&traits, 0) &&
            !posix_spawnattr_setsigmask(&traits, &none) &&
            !posix_spawnattr_setsigdefault(&traits, &all) &&
            !posix_spawnattr_setflags(&traits,
                POSIX_SPAWN_SETPGROUP | POSIX_SPAWN_SETSIGMASK | POSIX_SPAWN_SETSIGDEF);
        if (!ready || posix_spawnp(&pid, words[0], &files, &traits, words.data(), environ)) pid = -1;
        posix_spawn_file_actions_destroy(&files);
        posix_spawnattr_destroy(&traits);
        ::close(pair[1]);
        if (pid > 0) watch = static_cast<int>(syscall(SYS_pidfd_open, pid, 0));
        return watch >= 0;
    }

    bool move(bool sending, void *data, size_t bytes) {
        auto at = static_cast<char *>(data);
        bool dead = false;
        while (bytes) {
            auto count = sending ? send(line, at, bytes, MSG_NOSIGNAL | MSG_DONTWAIT)
                                 : recv(line, at, bytes, MSG_DONTWAIT);
            if (count > 0) {
                at += count;
                bytes -= static_cast<size_t>(count);
                continue;
            }
            if (!count) return false;
            if (errno == EINTR) continue;
            if (errno != EAGAIN || dead) return false;
            pollfd events[2] = {{line, static_cast<short>(sending ? POLLOUT : POLLIN), 0}, {watch, POLLIN, 0}};
            if (poll(events, 2, -1) < 0) {
                if (errno != EINTR) return false;
                continue;
            }
            dead = events[1].revents;
        }
        return true;
    }

    bool receive(uint32_t *out, size_t words, uint32_t &status) {
        uint32_t head[2];
        if (!move(false, head, sizeof head) || head[1] != (head[0] ? 0 : words)) return false;
        status = head[0];
        return status || move(false, out, words * sizeof *out);
    }

    void stop(int grace) {
        if (line >= 0) ::close(line);
        if (watch >= 0) {
            pollfd event = {watch, POLLIN, 0};
            while (poll(&event, 1, grace) < 0 && errno == EINTR) {}
            ::close(watch);
        }
        if (pid > 0) {
            kill(-pid, SIGKILL);
            while (waitpid(pid, nullptr, 0) < 0 && errno == EINTR) {}
        }
        line = watch = -1;
        pid = -1;
    }
};

Child child;
uint32_t vocabulary;

bool sound(const uint32_t *batch, size_t words, size_t wanted) {
    size_t place = 0, total = 0;
    while (place < words) {
        if (words - place < header) return false;
        size_t count = batch[place + 3];
        if (!count || count > words - place - header) return false;
        total += count + batch[place + 4];
        place += header + count;
    }
    return total == wanted;
}
}

extern "C" uint32_t callable_open(const uint8_t *config, size_t bytes, const uint32_t *limits, size_t limit_count,
                                  uint32_t *offers, size_t offer_count) try {
    std::vector<std::string> command;
    auto text = reinterpret_cast<const char *>(config);
    if (child.pid > 0 || limit_count != 3 || offer_count != 2 || bytes > UINT32_MAX) return 1;
    if (!Reader{text, text + bytes}.command(command)) return 1;
    uint32_t head[4] = {limits[0], limits[1], limits[2], static_cast<uint32_t>(bytes)};
    std::string body(text, bytes);
    uint32_t status = 1;
    vocabulary = limits[2];
    if (child.start(command) && child.move(true, head, sizeof head) && child.move(true, body.data(), bytes) &&
        child.receive(offers, offer_count, status) && !status && offers[0]) return 0;
    child.stop(0);
    return 1;
} catch (...) {
    child.stop(0);
    return 1;
}

extern "C" uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t words, uint32_t *next, size_t wanted) {
    if (child.pid <= 0 || words > UINT32_MAX || !sound(batch, words, wanted)) return 1;
    uint32_t head[2] = {mode, static_cast<uint32_t>(words)}, status = 1;
    bool good = child.move(true, head, sizeof head) &&
        child.move(true, const_cast<uint32_t *>(batch), words * sizeof *batch) && child.receive(next, wanted, status);
    for (size_t i = 0; good && !status && i < wanted; ++i)
        good = next[i] < vocabulary || next[i] == CALLABLE_FAILED;
    if (good) return status;
    child.stop(0);
    return 1;
}

extern "C" uint32_t callable_close() {
    child.stop(patience);
    return 0;
}
