#include "callable.h"
#include "channel.h"
#include <algorithm>
#include <cerrno>
#include <csignal>
#include <cstring>
#include <deque>
#include <poll.h>
#include <cstdio>
#include <spawn.h>
#include <string>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include <unordered_map>
#include <vector>

extern char **environ;

namespace {
constexpr int patience = 10000, moment = 200, most_starts = 5;
constexpr size_t header = 6, most_offers = 8192;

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

    std::string stop(int grace) {
        std::string why = "it closed its line";
        if (line >= 0) ::close(line);
        if (watch >= 0) {
            pollfd event = {watch, POLLIN, 0};
            while (poll(&event, 1, grace) < 0 && errno == EINTR) {}
            siginfo_t end = {};
            if (!waitid(P_PID, static_cast<id_t>(pid), &end, WEXITED | WNOHANG | WNOWAIT) && end.si_pid)
                why = (end.si_code == CLD_EXITED ? "exit code " : "signal ") + std::to_string(end.si_status);
            ::close(watch);
        }
        if (pid > 0) {
            kill(-pid, SIGKILL);
            kill(pid, SIGKILL);
            while (waitpid(pid, nullptr, 0) < 0 && errno == EINTR) {}
            while (waitpid(-pid, nullptr, 0) > 0 || errno == EINTR) {}
        }
        line = watch = -1;
        pid = -1;
        return why;
    }
};

struct Entry {
    uint32_t sequence, source, keep, count, draw, want;
    const uint32_t *tokens;
};

struct Text {
    std::vector<uint32_t> tokens, chosen{CALLABLE_FAILED};

    void cut(size_t keep) {
        tokens.resize(keep);
        chosen.resize(keep + 1);
    }
};

struct Call {
    uint32_t ticket, mode, wanted;
    std::vector<uint32_t> batch, answers{};
    std::vector<Entry> entries{};
    std::unordered_map<uint32_t, size_t> places{};
    size_t rest = 0, tried = 0;
    uint32_t status = 0;
    int crashes = 0;
    bool sent = false, apart = false, done = false;
};

Child child;
uint32_t vocabulary, later;
std::vector<uint32_t> extras, offer;
std::vector<std::string> command;
std::vector<char> opening;
channel flight{-1, 0, 1, {}, {}};
std::deque<Call> calls;
std::unordered_map<uint32_t, Text> texts;
std::unordered_map<uint32_t, bool> held;
bool starting, begun, over;
int starts;

bool ranged(const uint32_t *next, size_t count) {
    for (size_t i = 0; i < count; ++i)
        if (next[i] >= vocabulary && next[i] != CALLABLE_FAILED) return false;
    return true;
}

bool offered(uint32_t *offers) {
    uint32_t head[2];
    if (!child.move(false, head, sizeof head) || head[0] || head[1] < 2 || head[1] > most_offers) return false;
    offer.resize(head[1]);
    if (!child.move(false, offer.data(), head[1] * sizeof(uint32_t))) return false;
    if (offer.size() > 4) extras.assign(offer.begin() + 3, offer.end());
    offers[0] = offer[0];
    offers[1] = offer[1];
    later = offer.size() > 2 ? offer[2] : 0;
    return offers[0];
}

bool read(Call &call) {
    auto &batch = call.batch;
    size_t place = 0, total = 0;
    while (place < batch.size() && batch[place] != UINT32_MAX) {
        if (batch.size() - place < header) return false;
        auto at = &batch[place];
        if (!at[3] || at[3] > batch.size() - place - header) return false;
        call.places[at[0]] = call.entries.size();
        call.entries.push_back({at[0], at[1], at[2], at[3], at[4], at[5], at + header});
        total += at[5];
        place += header + at[3];
    }
    call.rest = place;
    return total == call.wanted;
}

uint32_t choice(uint32_t source, uint32_t place) {
    auto text = texts.find(source);
    return text != texts.end() && place < text->second.chosen.size() ? text->second.chosen[place] : CALLABLE_FAILED;
}

uint32_t named(uint32_t token, uint32_t source, size_t before) {
    if (token < CALLABLE_LATER) return token;
    uint32_t place = token - CALLABLE_LATER;
    while (before--) {
        auto found = calls[before].places.find(source);
        if (found == calls[before].places.end()) continue;
        auto &entry = calls[before].entries[found->second];
        if (place > entry.keep) return token;
        source = entry.source;
    }
    return choice(source, place);
}

void write(std::vector<uint32_t> &out, const Entry &entry, size_t before, bool whole) {
    auto text = texts.find(entry.source);
    whole = entry.keep && (whole || !held[entry.source]) && text != texts.end() && entry.keep <= text->second.tokens.size();
    uint32_t more = whole ? entry.keep : 0;
    out.insert(out.end(), {entry.sequence, whole ? entry.sequence : entry.source, entry.keep - more, entry.count + more, entry.draw, entry.want});
    if (whole) out.insert(out.end(), text->second.tokens.begin(), text->second.tokens.begin() + more);
    for (uint32_t i = 0; i < entry.count; ++i) out.push_back(named(entry.tokens[i], entry.source, before));
}

void settings(std::vector<uint32_t> &out, const Call &call, size_t wanted) {
    size_t at = call.rest + 1;
    for (size_t i = 0; i < wanted && at < call.batch.size(); ++i) at += 1 + size_t{call.batch[at]};
    if (at >= call.batch.size() || call.batch[at] >= call.batch.size() - at) return;
    out.push_back(UINT32_MAX);
    out.insert(out.end(), call.batch.begin() + at, call.batch.begin() + at + 1 + call.batch[at]);
}

void send(Call &call, size_t before) {
    std::vector<uint32_t> out;
    out.reserve(call.batch.size() + 2);
    out.assign(2, call.mode);
    if (call.apart) {
        write(out, call.entries[call.tried], before, true);
        settings(out, call, call.tried);
        held[call.entries[call.tried].sequence] = true;
    } else {
        for (auto &entry : call.entries) write(out, entry, before, false);
        for (auto &entry : call.entries) held[entry.sequence] = true;
        out.insert(out.end(), call.batch.begin() + call.rest, call.batch.end());
    }
    out[1] = static_cast<uint32_t>(out.size() - 2);
    channel_put(&flight, out.data(), out.size());
    call.sent = true;
}

void push() {
    bool calm = std::none_of(calls.begin(), calls.end(), [](const Call &call) { return call.crashes; });
    for (size_t i = 0; i < calls.size() && (calm || !i) && !starting && !flight.closed; ++i)
        if (!calls[i].sent && !calls[i].done) send(calls[i], i);
    channel_move(&flight);
}

void settle(const Call &call) {
    std::vector<Text> made(call.entries.size());
    std::vector<uint32_t> fed;
    for (size_t i = 0; i < made.size(); ++i) {
        auto &entry = call.entries[i];
        auto text = texts.find(entry.source);
        for (uint32_t k = 0; k < entry.count; ++k) fed.push_back(named(entry.tokens[k], entry.source, 0));
        if (!entry.keep || entry.source == entry.sequence || text == texts.end() || entry.keep > text->second.tokens.size()) continue;
        made[i].tokens.assign(text->second.tokens.begin(), text->second.tokens.begin() + entry.keep);
        made[i].chosen.assign(text->second.chosen.begin(), text->second.chosen.begin() + entry.keep + 1);
    }
    auto token = fed.begin();
    auto answer = call.answers.begin();
    for (size_t i = 0; i < made.size(); ++i) {
        auto &entry = call.entries[i];
        auto &text = texts[entry.sequence];
        if (!entry.keep || entry.source != entry.sequence) text = std::move(made[i]);
        size_t total = size_t{entry.count} + entry.draw;
        bool good = entry.keep <= text.tokens.size() && entry.want <= total && !(entry.want && *answer == CALLABLE_FAILED);
        if (good) {
            text.cut(entry.keep);
            text.tokens.insert(text.tokens.end(), token, token + entry.count);
            text.tokens.insert(text.tokens.end(), answer + entry.want - std::min(entry.want, entry.draw + 1), answer + entry.want - (entry.want ? 1 : 0));
            text.chosen.resize(text.chosen.size() + total - entry.want, CALLABLE_FAILED);
            text.chosen.insert(text.chosen.end(), answer, answer + entry.want);
        } else {
            texts.erase(entry.sequence);
        }
        token += entry.count;
        answer += entry.want;
    }
}

void open_line() {
    channel_open(&flight, child.line, flight.watch);
    epoll_event event{};
    event.events = EPOLLIN;
    if (epoll_ctl(flight.watch, EPOLL_CTL_ADD, child.watch, &event)) flight.closed = 1;
}

void blame() {
    for (auto &call : calls) {
        call.crashes += call.sent;
        if (call.sent && call.crashes > 1 && !call.apart) {
            call.apart = true;
            if (call.entries.size() > 1) call.sent = false;
        }
        if (call.sent && call.apart) {
            if (!call.entries.empty()) call.answers.resize(call.answers.size() + call.entries[call.tried].want, CALLABLE_FAILED);
            call.done = ++call.tried >= call.entries.size();
        }
        call.sent = false;
    }
}

bool again() {
    int watch = flight.watch;
    channel_close(&flight);
    flight.watch = watch;
    auto why = child.stop(moment);
    blame();
    held.clear();
    auto left = std::count_if(calls.begin(), calls.end(), [](const Call &call) { return !call.done; });
    if (starts == most_starts) {
        fprintf(stderr, "%s: ended (%s), and %d starts brought no answer, so it is given up\n", command.back().c_str(), why.c_str(), starts);
        return false;
    }
    fprintf(stderr, "%s: ended (%s), start %d of at most %d in a row, %zu calls to ask\n", command.back().c_str(), why.c_str(), ++starts,
            most_starts, static_cast<size_t>(left));
    starting = true;
    if (!child.start(command)) return true;
    open_line();
    auto room = store_room(&flight.out, opening.size());
    if (!room) return false;
    std::copy(opening.begin(), opening.end(), room);
    flight.out.size = opening.size();
    channel_listen(&flight, EPOLL_CTL_MOD);
    return true;
}

enum class Heard { nothing, reply, wrong };

Heard wrong(const char *what) {
    fprintf(stderr, "%s: %s, so it is given up\n", command.back().c_str(), what);
    return Heard::wrong;
}

Heard hear() {
    uint32_t head[2];
    if (!channel_has(&flight, 2)) return Heard::nothing;
    channel_peek(&flight, head, 2);
    if (starting) {
        if (head[0]) flight.closed = 1;
        if (head[0]) return Heard::nothing;
        if (head[1] != offer.size()) return wrong("it offers something else than before");
        std::vector<uint32_t> words(2 + offer.size());
        if (!channel_has(&flight, words.size())) return Heard::nothing;
        channel_take(&flight, words.data(), words.size());
        starting = false;
        return std::equal(offer.begin(), offer.end(), words.begin() + 2) ? Heard::reply : wrong("it offers something else than before");
    }
    if (calls.empty() || !calls[0].sent) return wrong("its reply breaks the protocol");
    auto &call = calls[0];
    uint32_t wanted = call.apart ? call.entries[call.tried].want : call.wanted;
    if (head[0] ? head[1] != 0 : head[1] < wanted) return wrong("its reply breaks the protocol");
    if (!channel_has(&flight, 2 + size_t{head[1]})) return Heard::nothing;
    channel_take(&flight, head, 2);
    size_t had = call.answers.size();
    call.answers.resize(had + (head[0] ? wanted : head[1]), CALLABLE_FAILED);
    if (!head[0]) channel_take(&flight, &call.answers[had], head[1]);
    if (!ranged(&call.answers[had], wanted)) return wrong("it answers outside the vocabulary");
    starts = 0;
    if (call.apart) call.answers.resize(had + wanted);
    else call.status = head[0];
    call.sent = false;
    call.done = !call.apart || ++call.tried == call.entries.size();
    return Heard::reply;
}

bool lost() {
    child.stop(0);
    over = true;
    return false;
}

bool collect(bool &found) {
    if (over) return false;
    for (found = false;;) {
        if (!calls.empty() && calls[0].done) return found = true;
        pollfd end = {child.watch, POLLIN, 0};
        bool ended = child.watch >= 0 && poll(&end, 1, 0) > 0;
        if (!flight.closed) channel_move(&flight);
        auto heard = hear();
        if (heard == Heard::wrong) return lost();
        if (heard == Heard::reply) push();
        else if (!ended && !flight.closed) return true;
        else if (!again()) return lost();
    }
}

bool take(uint32_t ticket, uint32_t mode, const uint32_t *batch, size_t words, size_t wanted) {
    if (over || !flight.watch || words > UINT32_MAX || wanted > UINT32_MAX) return false;
    Call call{ticket, mode, static_cast<uint32_t>(wanted), {batch, batch + words}};
    if (!read(call)) return false;
    calls.push_back(std::move(call));
    push();
    return true;
}
}

extern "C" uint32_t callable_open(const uint8_t *config, size_t bytes, const uint32_t *limits, size_t limit_count,
                                  uint32_t *offers, size_t offer_count) try {
    auto text = reinterpret_cast<const char *>(config);
    if (child.pid > 0 || limit_count != 3 || offer_count != 2 || bytes > UINT32_MAX) return 1;
    command.clear();
    if (!Reader{text, text + bytes}.command(command)) return 1;
    uint32_t head[4] = {limits[0], limits[1], limits[2], static_cast<uint32_t>(bytes)};
    opening.assign(reinterpret_cast<const char *>(head), reinterpret_cast<const char *>(head) + sizeof head);
    opening.insert(opening.end(), text, text + bytes);
    vocabulary = limits[2];
    extras = {limits[0], 0, 0};
    prctl(PR_SET_CHILD_SUBREAPER, 1);
    if (child.start(command) && child.move(true, opening.data(), opening.size()) && offered(offers)) {
        flight.watch = epoll_create1(EPOLL_CLOEXEC);
        if (flight.watch > 0) open_line();
        if (!flight.closed) return 0;
    }
    child.stop(0);
    return 1;
} catch (...) {
    child.stop(0);
    return 1;
}

extern "C" uint32_t callable_step(uint32_t mode, const uint32_t *batch, size_t words, uint32_t *next, size_t wanted) try {
    if (!calls.empty() || !take(0, mode, batch, words, wanted)) return 1;
    for (bool found;;) {
        if (!collect(found)) return 1;
        if (found) break;
        pollfd event = {flight.watch, POLLIN, 0};
        poll(&event, 1, -1);
    }
    auto call = std::move(calls.front());
    calls.pop_front();
    settle(call);
    std::copy_n(call.answers.begin(), wanted, next);
    return call.status;
} catch (...) {
    lost();
    return 1;
}

extern "C" uint32_t callable_extras(uint32_t *words, size_t room) {
    if (extras.size() > room) return 0;
    std::copy(extras.begin(), extras.end(), words);
    return static_cast<uint32_t>(extras.size());
}

extern "C" int callable_begin(uint32_t *names) {
    if (over || !flight.watch || begun) return -1;
    begun = true;
    *names = later;
    return flight.watch;
}

extern "C" uint32_t callable_submit(uint32_t ticket, uint32_t mode, const uint32_t *batch, size_t words, size_t wanted) try {
    return !take(ticket, mode, batch, words, wanted);
} catch (...) {
    return 1;
}

extern "C" uint32_t callable_collect(uint32_t *ticket, uint32_t *count, uint32_t *next, size_t room) try {
    bool found;
    if (!collect(found)) return CALLABLE_FAILED;
    if (!found) return 0;
    auto call = std::move(calls.front());
    calls.pop_front();
    if (call.answers.size() > room) return lost(), CALLABLE_FAILED;
    settle(call);
    *ticket = call.ticket;
    *count = static_cast<uint32_t>(call.answers.size());
    std::copy(call.answers.begin(), call.answers.end(), next);
    push();
    return CALLABLE_ANSWER;
} catch (...) {
    lost();
    return CALLABLE_FAILED;
}

extern "C" uint32_t callable_close() {
    int watch = flight.watch;
    channel_close(&flight);
    child.stop(starting ? 0 : patience);
    if (watch > 0) ::close(watch);
    flight.watch = 0;
    over = true;
    return 0;
}
