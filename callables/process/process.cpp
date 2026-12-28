#include "callable.h"
#include "channel.h"
#include <algorithm>
#include <cerrno>
#include <csignal>
#include <cstring>
#include <deque>
#include <poll.h>
#include <cstdio>
#include <ctime>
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

    bool command(std::vector<std::string> &out, std::string &calls) {
        if (!take('{')) return false;
        do {
            std::string key;
            if (!string(key) || !take(':')) return false;
            if (key == "calls") {
                calls.clear();
                if (!string(calls)) return false;
                continue;
            }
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
                why = (end.si_code == CLD_EXITED ? "exit code " : "signal ") + std::to_string(end.si_status) +
                    (end.si_code != CLD_EXITED && end.si_status == SIGALRM ? ", a pass took longer than pass_seconds" : "");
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
    size_t place;
};

struct Part {
    size_t from, to;
};

struct Text {
    std::vector<uint32_t> tokens, chosen{CALLABLE_FAILED};
    bool waits = false;

    void cut(size_t keep) {
        tokens.resize(keep);
        chosen.resize(keep + 1);
    }

    uint32_t choice(size_t place) const { return place < chosen.size() ? chosen[place] : waits ? CALLABLE_AGAIN : CALLABLE_FAILED; }

    void wait(size_t keep, const uint32_t *fed, size_t count) {
        if (keep > tokens.size()) count = 0;
        else cut(keep);
        tokens.insert(tokens.end(), fed, std::find_if(fed, fed + count, [](uint32_t token) { return token >= CALLABLE_LATER; }));
        chosen.assign(tokens.size() + 1, CALLABLE_AGAIN);
        waits = true;
    }
};

struct Call {
    uint32_t ticket, mode, wanted;
    std::vector<uint32_t> batch, answers{};
    std::vector<Entry> entries{};
    std::vector<uint32_t> given{};
    std::unordered_map<uint32_t, size_t> places{};
    std::deque<Part> parts{};
    size_t start = 0, rest = 0;
    uint32_t number = 0;
    int crashes = 0;
    bool sent = false, apart = false, done = false;

    void divide(size_t from, size_t to, size_t size) {
        apart = true;
        answers.resize(wanted, CALLABLE_FAILED);
        std::deque<Part> made;
        for (; from < to; from += size) made.push_back({from, std::min(to, from + size)});
        parts.insert(parts.begin(), made.begin(), made.end());
    }

    Part take() {
        if (!apart) return {0, entries.size()};
        auto part = parts.front();
        parts.pop_front();
        return part;
    }

    Part next() const { return apart ? parts.front() : Part{0, entries.size()}; }

    bool writes(uint32_t sequence) const {
        return places.count(sequence) || std::find(given.begin(), given.end(), sequence) != given.end();
    }

    bool touches(const Call &other) const {
        return std::any_of(given.begin(), given.end(), [&](uint32_t sequence) { return other.writes(sequence); }) ||
            std::any_of(entries.begin(), entries.end(), [&](const Entry &entry) {
                return other.writes(entry.sequence) || (entry.keep && other.writes(entry.source)); });
    }

    bool follows(const Call &other) const { return touches(other) || other.touches(*this); }
};

Child child;
uint32_t vocabulary, later, asks, probed;
uint32_t memory[2];
std::vector<uint32_t> extras, offer;
std::vector<std::string> command;
std::vector<char> opening;
std::string put_times;
channel flight{-1, 0, 1, {}, {}};
std::deque<Call> calls;
std::unordered_map<uint32_t, Text> texts;
std::unordered_map<uint32_t, bool> held;
std::deque<uint32_t> unanswered;
bool starting, begun, over, probing, numbered;
int starts;

bool ranged(const uint32_t *next, size_t count) {
    for (size_t i = 0; i < count; ++i)
        if (next[i] >= vocabulary && next[i] < CALLABLE_AGAIN) return false;
    return true;
}

bool offered(uint32_t *offers) {
    uint32_t head[2];
    if (!child.move(false, head, sizeof head) || head[0] || head[1] < 2 || head[1] > most_offers) return false;
    offer.resize(head[1]);
    if (!child.move(false, offer.data(), head[1] * sizeof(uint32_t))) return false;
    bool shares = offer.size() > 4 && offer[2] & 2;
    if (shares) std::copy_n(offer.begin() + 3, 2, memory);
    ptrdiff_t more = shares ? 5 : 3;
    if (offer.end() - offer.begin() > more + 1) extras.assign(offer.begin() + more, offer.end());
    offers[0] = offer[0];
    offers[1] = offer[1];
    later = offer.size() > 2 ? offer[2] & 1 : 0;
    numbered = offer.size() > 2 && offer[2] & 4;
    return offers[0];
}

bool read(Call &call) {
    auto &batch = call.batch;
    size_t place = 0, total = 0;
    for (; batch.size() - place >= header && batch[place] != UINT32_MAX && !batch[place + 3]; place += header) {
        if (batch[place + 2] || batch[place + 4] || batch[place + 5]) return false;
        call.given.push_back(batch[place]);
    }
    call.start = place;
    while (place < batch.size() && batch[place] != UINT32_MAX) {
        if (batch.size() - place < header) return false;
        auto at = &batch[place];
        if (!at[3] || at[3] > batch.size() - place - header) return false;
        call.places[at[0]] = call.entries.size();
        call.entries.push_back({at[0], at[1], at[2], at[3], at[4], at[5], at + header, total});
        total += at[5];
        place += header + at[3];
    }
    call.rest = place;
    return total == call.wanted;
}

uint32_t choice(uint32_t source, uint32_t place) {
    auto text = texts.find(source);
    return text == texts.end() ? CALLABLE_FAILED : text->second.choice(place);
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
    whole = entry.keep && (whole || !held[entry.source]);
    bool known = whole && text != texts.end() && entry.keep <= text->second.tokens.size();
    uint32_t more = known ? entry.keep : 0, keep = known ? 0 : whole ? UINT32_MAX : entry.keep;
    out.insert(out.end(), {entry.sequence, known ? entry.sequence : entry.source, keep, entry.count + more, entry.draw, entry.want});
    if (known) out.insert(out.end(), text->second.tokens.begin(), text->second.tokens.begin() + more);
    for (uint32_t i = 0; i < entry.count; ++i) out.push_back(named(entry.tokens[i], entry.source, before));
}

void settings(std::vector<uint32_t> &out, const Call &call, Part part) {
    size_t at = call.rest + 1, from = at;
    size_t given = call.given.size();
    for (size_t i = 0; i < given + part.to && at < call.batch.size(); ++i) {
        if (i == given + part.from) from = at;
        at += 1 + size_t{call.batch[at]};
    }
    if (at > call.batch.size() || from == at) return;
    out.push_back(UINT32_MAX);
    out.insert(out.end(), call.batch.begin() + from, call.batch.begin() + at);
}

void put_time() {
    auto file = put_times.empty() ? nullptr : fopen((put_times + ".put").c_str(), "a");
    if (!file) return;
    timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    fprintf(file, "%u %lld.%06ld\n", asks, static_cast<long long>(now.tv_sec), now.tv_nsec / 1000);
    fclose(file);
}

uint32_t ask(const uint32_t *words, size_t count) {
    put_time();
    channel_put(&flight, words, count);
    unanswered.push_back(asks);
    return asks++;
}

void send(Call &call, size_t before) {
    std::vector<uint32_t> out;
    out.reserve(call.batch.size() + 2);
    out.assign(2, call.mode);
    auto part = call.next();
    if (!call.apart) {
        out.insert(out.end(), call.batch.begin(), call.batch.begin() + static_cast<ptrdiff_t>(call.start));
        for (auto sequence : call.given) held.erase(sequence);
    }
    for (size_t i = part.from; i < part.to; ++i) write(out, call.entries[i], before, call.apart);
    for (size_t i = part.from; i < part.to; ++i) held[call.entries[i].sequence] = true;
    if (call.apart) settings(out, call, part);
    else out.insert(out.end(), call.batch.begin() + call.rest, call.batch.end());
    out[1] = static_cast<uint32_t>(out.size() - 2);
    call.number = ask(out.data(), out.size());
    call.sent = true;
}

void forget() {
    std::vector<uint32_t> out{0, 0};
    for (auto [sequence, there] : held)
        if (there) out.insert(out.end(), {sequence, sequence, 0, 0, 0, 0});
    held.clear();
    if (!memory[0] || out.size() == 2) return;
    out[1] = static_cast<uint32_t>(out.size() - 2);
    ask(out.data(), out.size());
}

void probe() {
    const uint32_t one[] = {0, header + 1, 0, 0, 0, 1, 0, 1, 0};
    probed = ask(one, std::size(one));
    held[0] = probing = true;
}

bool calm() {
    return std::none_of(calls.begin(), calls.end(), [](const Call &call) { return call.crashes || call.apart; });
}

void push() {
    for (size_t i = 0; i < calls.size() && (!i || calm()) && !starting && !probing && !flight.closed; ++i)
        if (!calls[i].sent && !calls[i].done) send(calls[i], i);
    channel_move(&flight);
}

void settle(const Call &call) {
    for (auto sequence : call.given) texts.erase(sequence);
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
        bool whole = entry.keep <= text.tokens.size() && entry.want <= total;
        if (entry.want && *answer == CALLABLE_AGAIN) {
            text.wait(entry.keep, fed.data() + (token - fed.begin()), entry.count);
        } else if (whole && !(entry.want && *answer == CALLABLE_FAILED)) {
            text.waits = false;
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
        if (call.sent && ++call.crashes > 1) {
            auto part = call.take();
            call.answers.resize(call.wanted, CALLABLE_FAILED);
            if (part.to > part.from + 1) call.divide(part.from, part.to, 1);
            call.done = call.parts.empty();
        }
        call.sent = false;
    }
}

void raised(Call &call) {
    bool first = !call.apart;
    auto part = call.take();
    auto size = part.to - part.from;
    if (size > 1 || (size && first)) call.divide(part.from, part.to, (size + 1) / 2);
    for (auto &other : calls) {
        if (&other == &call || other.sent)
            for (auto sequence : other.given) held[sequence] = true;
        other.sent = false;
    }
    forget();
    if (!call.parts.empty()) return;
    call.answers.resize(call.wanted, CALLABLE_FAILED);
    call.done = !size;
    if (size) probe();
}

bool again(const char *reason) {
    int watch = flight.watch;
    channel_close(&flight);
    flight.watch = watch;
    auto why = child.stop(moment);
    if (reason) why = reason;
    blame();
    held.clear();
    unanswered.clear();
    asks = 0;
    if (probing) calls[0].divide(0, calls[0].entries.size(), calls[0].entries.size());
    probing = false;
    auto left = std::count_if(calls.begin(), calls.end(), [](const Call &call) { return !call.done; });
    if (starts == most_starts) {
        fprintf(stderr, "%s: %s (%s), and %d starts brought no answer, so it is given up\n", command.back().c_str(), reason ? "replaced" : "ended", why.c_str(), starts);
        return false;
    }
    fprintf(stderr, "%s: %s (%s), start %d of at most %d in a row, %zu calls to ask\n", command.back().c_str(), reason ? "replaced" : "ended", why.c_str(), ++starts,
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

enum class Heard { nothing, reply, broken, wrong };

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
    if (head[0] && head[1] != numbered) return wrong("its reply breaks the protocol");
    if (unanswered.empty() || head[1] < numbered) return wrong("its reply breaks the protocol");
    if (!channel_has(&flight, 2 + size_t{head[1]})) return Heard::nothing;
    channel_take(&flight, head, 2);
    std::vector<uint32_t> words(head[1]);
    channel_take(&flight, words.data(), words.size());
    auto told = numbered ? std::find(unanswered.begin(), unanswered.end(), words[0]) : unanswered.begin();
    if (told == unanswered.end()) return wrong("it answers a call that is not open");
    auto number = *told;
    unanswered.erase(told);
    if (numbered) words.erase(words.begin());
    if (probing && number == probed) {
        if (words.empty() || words[0] >= vocabulary) return Heard::broken;
        probing = false;
        forget();
        starts = 0;
        calls[0].done = true;
        return Heard::reply;
    }
    auto asked = std::find_if(calls.begin(), calls.end(), [&](const Call &call) { return call.sent && call.number == number; });
    if (asked == calls.end()) return Heard::reply;
    auto &call = *asked;
    auto part = call.next();
    size_t from = part.from < part.to ? call.entries[part.from].place : 0;
    size_t wanted = (part.to < call.entries.size() ? call.entries[part.to].place : call.wanted) - from;
    if (!head[0] && words.size() < wanted) return wrong("its reply breaks the protocol");
    call.sent = false;
    if (head[0]) {
        raised(call);
        return Heard::reply;
    }
    starts = 0;
    if (!ranged(words.data(), wanted)) return wrong("it answers outside the vocabulary");
    if (call.apart) {
        std::copy_n(words.begin(), wanted, call.answers.begin() + static_cast<ptrdiff_t>(from));
        call.take();
    } else {
        call.answers = std::move(words);
    }
    call.done = call.parts.empty();
    return Heard::reply;
}

bool lost() {
    child.stop(0);
    over = true;
    return false;
}

size_t finished() {
    for (size_t i = 0; i < calls.size() && (!i || (numbered && calm())); ++i)
        if (calls[i].done && std::none_of(calls.begin(), calls.begin() + static_cast<ptrdiff_t>(i), [&](const Call &other) { return calls[i].follows(other); })) return i;
    return calls.size();
}

Call hand_over(size_t place) {
    auto call = std::move(calls[place]);
    calls.erase(calls.begin() + static_cast<ptrdiff_t>(place));
    settle(call);
    return call;
}

bool collect(size_t &place) {
    if (over) return false;
    for (;;) {
        if ((place = finished()) < calls.size()) return true;
        pollfd end = {child.watch, POLLIN, 0};
        bool ended = child.watch >= 0 && poll(&end, 1, 0) > 0;
        if (!flight.closed) channel_move(&flight);
        auto heard = hear();
        if (heard == Heard::wrong) return lost();
        if (heard == Heard::reply) push();
        else if (heard == Heard::nothing && !ended && !flight.closed) return true;
        else if (!again(heard == Heard::broken ? "it raised an error for every entry and for a single token" : nullptr)) return lost();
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
    put_times.clear();
    if (!Reader{text, text + bytes}.command(command, put_times)) return 1;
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
    for (size_t place;;) {
        if (!collect(place)) return 1;
        if (place < calls.size()) break;
        pollfd event = {flight.watch, POLLIN, 0};
        poll(&event, 1, -1);
    }
    auto call = hand_over(0);
    std::copy_n(call.answers.begin(), wanted, next);
    return 0;
} catch (...) {
    lost();
    return 1;
}

extern "C" uint32_t callable_extras(uint32_t *words, size_t room) {
    if (extras.size() > room) return 0;
    std::copy(extras.begin(), extras.end(), words);
    return static_cast<uint32_t>(extras.size());
}

extern "C" uint32_t callable_memory(uint32_t *words, size_t room) {
    if (!memory[0] || room < 2) return 0;
    std::copy_n(memory, 2, words);
    return 2;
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
    size_t place;
    if (!collect(place)) return CALLABLE_FAILED;
    if (place == calls.size()) return 0;
    if (calls[place].answers.size() > room) return lost(), CALLABLE_FAILED;
    auto call = hand_over(place);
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
