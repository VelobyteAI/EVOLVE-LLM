#include "callable.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dlfcn.h>
#include <fstream>
#include <iterator>
#include <poll.h>
#include <random>
#include <sstream>
#include <string>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#include <vector>

namespace {
using Words = std::vector<uint32_t>;
constexpr uint32_t unwritten = 0xa5a5a5a5;
constexpr size_t margin = 16;

struct Entry {
    uint32_t sequence, source, keep;
    Words tokens;
    uint32_t draw = 0;
    uint32_t want = 0;
    Words settings = {};

    uint32_t appended() const { return static_cast<uint32_t>(tokens.size()) + draw; }
    uint32_t wanted() const { return want ? want : appended(); }
};

struct Check {
    std::string name;
    size_t compared = 0;
    size_t wrong = 0;
    std::string first;

    void expect(bool good, const std::string &what) {
        ++compared;
        if (!good && !wrong++) first = what;
    }
};

Words flat(const std::vector<Entry> &entries, const Words &notes = {}) {
    Words batch;
    for (auto &e : entries) {
        batch.insert(batch.end(), {e.sequence, e.source, e.keep, static_cast<uint32_t>(e.tokens.size()), e.draw, e.wanted()});
        batch.insert(batch.end(), e.tokens.begin(), e.tokens.end());
    }
    if (notes.empty() && std::all_of(entries.begin(), entries.end(), [](auto &e) { return e.settings.empty(); })) return batch;
    batch.push_back(UINT32_MAX);
    for (auto &e : entries) {
        batch.push_back(static_cast<uint32_t>(e.settings.size()));
        batch.insert(batch.end(), e.settings.begin(), e.settings.end());
    }
    batch.insert(batch.end(), notes.begin(), notes.end());
    return batch;
}

size_t wanted(const std::vector<Entry> &entries) {
    size_t total = 0;
    for (auto &e : entries) total += e.wanted();
    return total;
}

struct Supply {
    uint32_t sequences, length, vocabulary;
    decltype(&callable_open) open = nullptr;
    decltype(&callable_step) step = nullptr;
    decltype(&callable_close) close = nullptr;
    decltype(&callable_extras) extras = nullptr;
    uint32_t (*memory)(uint32_t *, size_t) = nullptr;
    decltype(&callable_begin) begin = nullptr;
    decltype(&callable_submit) submit = nullptr;
    decltype(&callable_collect) collect = nullptr;
    uint32_t offers[2] = {unwritten, unwritten}, told[2] = {0, 1};
    bool waits = false;
    Check form{"form", 0, 0, {}};
    Check answered{"answered", 0, 0, {}};

    const char *load(const char *path) {
        auto library = dlopen(path, RTLD_NOW | RTLD_LOCAL);
        if (!library) return dlerror();
        auto find = [&](auto &function, const char *name) { function = reinterpret_cast<std::decay_t<decltype(function)>>(dlsym(library, name)); };
        find(open, "callable_open");
        find(step, "callable_step");
        find(close, "callable_close");
        find(extras, "callable_extras");
        find(memory, "callable_memory");
        find(begin, "callable_begin");
        find(submit, "callable_submit");
        find(collect, "callable_collect");
        return open && step && close ? nullptr : "the library lacks one of the three functions";
    }

    bool opens(const std::string &config) {
        const uint32_t limits[3] = {sequences, length, vocabulary};
        return !open(reinterpret_cast<const uint8_t *>(config.data()), config.size(), limits, 3, offers, 2);
    }

    size_t takes(size_t tokens) const { return (tokens + told[1] - 1) / told[1] * told[1]; }

    bool roomy() const { return !told[0] || sequences * takes(length) <= told[0]; }

    std::vector<Words> call(const std::vector<Entry> &entries, uint32_t mode = 0, bool lawful = true, const Words &notes = {}) {
        Words batch = flat(entries, notes);
        size_t total = wanted(entries);
        Words sent = batch, next(total + margin, unwritten);
        auto status = step(mode, sent.data(), sent.size(), next.data(), total);
        form.expect(sent == batch, "the batch was changed");
        std::fill(sent.begin(), sent.end(), unwritten);
        form.expect(std::all_of(next.end() - margin, next.end(), [](auto w) { return w == unwritten; }),
                    "words were written after the last answer");
        std::vector<Words> answers;
        size_t place = 0;
        for (auto &e : entries) {
            auto from = next.begin() + static_cast<ptrdiff_t>(place);
            Words words(from, from + static_cast<ptrdiff_t>(e.wanted()));
            place += words.size();
            if (status) std::fill(words.begin(), words.end(), CALLABLE_FAILED);
            auto failed = static_cast<size_t>(std::count(words.begin(), words.end(), CALLABLE_FAILED));
            form.expect(!failed || failed == words.size(), "an entry failed in only some of its words");
            form.expect(std::all_of(words.begin(), words.end(),
                [&](auto w) { return w < vocabulary || w >= CALLABLE_AGAIN; }), "an answer is outside the vocabulary");
            auto early = static_cast<size_t>(std::count(words.begin(), words.end(), CALLABLE_AGAIN));
            form.expect(!early || early == words.size(), "an entry is not ready in only some of its words");
            form.expect(!early || (waits && !e.settings.empty()), "an entry without a schema is not ready");
            if (lawful) answered.expect(!failed, status ? "a lawful step failed" : "a lawful entry failed");
            answers.push_back(std::move(words));
        }
        return answers;
    }
};

Words slice(const Words &all, size_t from, size_t to) {
    return {all.begin() + static_cast<ptrdiff_t>(from), all.begin() + static_cast<ptrdiff_t>(to)};
}

struct Text {
    Words tokens, answers;
    uint32_t prompt;
};

struct Dice {
    std::mt19937 random{20260101};

    uint32_t below(uint32_t n) { return static_cast<uint32_t>(random() % n); }
    uint32_t between(uint32_t low, uint32_t high) { return low + below(high - low + 1); }
};

struct Trial : Dice {
    Supply &supply;
    std::vector<Text> texts;
    std::vector<Check> checks;

    void same(Check &check, const Text &text, size_t from, const Words &got, const char *what) {
        for (size_t i = 0; i < got.size(); ++i)
            check.expect(got[i] == text.answers[from + i], std::string(what) + ", position " + std::to_string(from + i) +
                ": got " + std::to_string(got[i]) + ", expected " + std::to_string(text.answers[from + i]));
    }

    void drawn(Check &check, const Text &text, size_t from, const Words &got, const char *what) {
        size_t good = 0;
        while (good < got.size() && got[good] == text.answers[from + good]) ++good;
        same(check, text, from, slice(got, 0, std::min(good + 1, got.size())), what);
    }

    Entry part(const Text &text, uint32_t sequence, uint32_t from, uint32_t to) {
        return {sequence, sequence, from, slice(text.tokens, from, to)};
    }

    Words wrong(const Text &text, uint32_t from, uint32_t count) {
        Words guesses;
        for (uint32_t i = 0; i < count; ++i) guesses.push_back(below(supply.vocabulary));
        if (count && from < text.tokens.size() && guesses[0] == text.tokens[from])
            guesses[0] = (guesses[0] + 1) % supply.vocabulary;
        return guesses;
    }

    Check &begin(const char *name) {
        checks.push_back({name, 0, 0, {}});
        return checks.back();
    }

    void reference() {
        uint32_t count = std::min(supply.sequences - 1, 8u);
        for (uint32_t n = 0; n < count; ++n) {
            uint32_t s = supply.roomy() ? n : 0, size = n ? between(supply.length / 2, supply.length) : supply.length;
            Text text;
            text.prompt = between(1, size / 2);
            for (uint32_t i = 0; i < text.prompt; ++i) text.tokens.push_back(below(supply.vocabulary));
            text.answers = supply.call({{s, s, 0, text.tokens}})[0];
            while (text.tokens.size() < size) {
                auto choice = text.answers.back();
                if (choice >= supply.vocabulary) choice = 0;
                auto keep = static_cast<uint32_t>(text.tokens.size());
                text.tokens.push_back(choice);
                text.answers.push_back(supply.call({{s, s, keep, {choice}}})[0][0]);
            }
            texts.push_back(text);
        }
    }

    uint32_t size(const Text &text) { return static_cast<uint32_t>(text.tokens.size()); }

    void whole(Check &check, const Text &text, uint32_t sequence, const char *what) {
        same(check, text, 0, supply.call({part(text, sequence, 0, size(text))})[0], what);
    }

    void chunks() {
        auto &check = begin("chunks");
        for (uint32_t s = 0; s < texts.size(); ++s) {
            auto &text = texts[s];
            whole(check, text, s, "everything in one call");
            for (uint32_t at = 0; at < size(text);) {
                auto to = std::min(size(text), at + between(1, 9));
                same(check, text, at, supply.call({part(text, s, at, to)})[0], "pieces of random size");
                at = to;
            }
        }
    }

    void rollback() {
        auto &check = begin("rollback");
        auto &text = texts[0];
        whole(check, text, 0, "before any rollback");
        for (int trial = 0; trial < 12; ++trial) {
            auto keep = between(1, size(text) - 2);
            auto right = between(0, std::min(3u, size(text) - keep - 1));
            auto tokens = slice(text.tokens, keep, keep + right);
            auto guesses = wrong(text, keep + right, between(1, std::min(4u, size(text) - keep - right)));
            tokens.insert(tokens.end(), guesses.begin(), guesses.end());
            auto got = supply.call({{0, 0, keep, tokens}})[0];
            same(check, text, keep, slice(got, 0, right), "right guesses before a wrong one");
            same(check, text, keep + right, supply.call({part(text, 0, keep + right, size(text))})[0],
                 "after wrong guesses were forgotten");
        }
    }

    void reuse() {
        auto &check = begin("reuse");
        for (auto &text : texts) whole(check, text, 0, "a sequence started afresh");
        for (auto text = texts.rbegin(); text != texts.rend(); ++text) whole(check, *text, 0, "a sequence started afresh");
    }

    void idle() {
        auto &check = begin("idle");
        auto &text = texts[0];
        auto half = size(text) / 2;
        supply.call({part(text, 0, 0, half)});
        for (uint32_t s = 1; s < supply.sequences; ++s) {
            auto &other = texts[s % texts.size()];
            supply.call({part(other, s, 0, size(other))});
        }
        same(check, text, half, supply.call({part(text, 0, half, size(text))})[0], "after others ran");
    }

    void forks() {
        auto &check = begin("forks");
        auto &a = texts[0], &b = texts[1];
        auto cut = size(b) / 2, spare = supply.sequences - 1;
        supply.call({part(a, 0, 0, cut), part(b, 1, 0, cut)});
        for (int trial = 0; trial < 4; ++trial) {
            auto keep = between(1, cut);
            Entry fork{spare, 0, keep, slice(a.tokens, keep, size(a))};
            supply.call({part(b, spare, 0, size(b))});
            same(check, a, keep, supply.call({fork})[0], "a fork");
            auto back = between(1, keep);
            same(check, a, back, supply.call({part(a, spare, back, size(a))})[0], "a fork cut back into its copy");
        }
        same(check, a, cut, supply.call({part(a, 0, cut, size(a))})[0], "a source after its forks");
        for (bool swapped : {false, true}) {
            supply.call({part(a, 0, 0, cut), part(b, 1, 0, cut)});
            Entry left{0, 1, cut, slice(b.tokens, cut, size(b))};
            Entry right{1, 0, cut, slice(a.tokens, cut, size(a))};
            auto got = swapped ? supply.call({right, left}) : supply.call({left, right});
            same(check, b, cut, got[swapped], "two sequences exchanged");
            same(check, a, cut, got[!swapped], "two sequences exchanged");
        }
    }

    void draws() {
        auto &check = begin("draws");
        for (uint32_t s = 0; s < texts.size() && supply.offers[1]; ++s) {
            auto &text = texts[s];
            for (uint32_t at = text.prompt, from = 0; at < size(text);) {
                auto draw = between(1, std::min(supply.offers[1], size(text) - at));
                auto entry = part(text, s, from, at);
                entry.draw = draw;
                drawn(check, text, from, supply.call({entry})[0], "tokens drawn by the callable");
                from = at + draw;
                if (from >= size(text)) break;
                at = from + 1;
            }
        }
    }

    void wants() {
        auto &check = begin("wants");
        for (uint32_t s = 0; s < texts.size(); ++s) {
            auto &text = texts[s];
            for (uint32_t at = 0; at < size(text);) {
                auto entry = part(text, s, at, std::min(size(text), at + between(1, 16)));
                auto end = at + entry.appended();
                if (end >= text.prompt) entry.draw = between(0, std::min(supply.offers[1], size(text) - end));
                end += entry.draw;
                entry.want = below(2) ? entry.draw + 1 : between(entry.draw + 1, entry.appended());
                drawn(check, text, end - entry.want, supply.call({entry}, below(supply.offers[0]))[0], "the last answers");
                at = end;
            }
        }
    }

    void modes() {
        auto &check = begin("modes");
        for (uint32_t mode = 0; mode < std::min(supply.offers[0], 64u); ++mode)
            for (uint32_t s = 0; s < texts.size(); ++s)
                same(check, texts[s], 0, supply.call({part(texts[s], s, 0, size(texts[s]))}, mode)[0], "one mode");
        auto &text = texts[0];
        for (uint32_t at = 0; at < size(text);) {
            auto to = std::min(size(text), at + between(1, 4));
            same(check, text, at, supply.call({part(text, 0, at, to)}, below(supply.offers[0]))[0], "modes in turn");
            at = to;
        }
    }

    void batches() {
        auto &check = begin("batches");
        for (int round = 0; round < 3; ++round) {
            std::vector<uint32_t> home(texts.size()), at(texts.size());
            for (uint32_t i = 0; i < home.size(); ++i) home[i] = i;
            uint32_t spare = supply.sequences - 1;
            for (bool busy = true; busy;) {
                std::vector<Entry> entries;
                std::vector<uint32_t> who, right;
                bool moved = false;
                busy = false;
                for (uint32_t i = 0; i < texts.size(); ++i) {
                    auto &text = texts[i];
                    auto left = size(text) - at[i];
                    busy |= left > 0;
                    if (!left || !below(4)) continue;
                    auto take = between(1, std::min(left, below(3) ? 2u : 12u));
                    auto entry = part(text, home[i], at[i], at[i] + take);
                    if (!moved && !below(4)) {
                        moved = true;
                        std::swap(home[i], spare);
                        entry.sequence = home[i];
                    }
                    if (left > take && !below(3)) {
                        auto guesses = wrong(text, at[i] + take, between(1, std::min(3u, left - take)));
                        entry.tokens.insert(entry.tokens.end(), guesses.begin(), guesses.end());
                    }
                    entry.want = below(2) ? entry.appended() : between(1, entry.appended());
                    entries.push_back(entry);
                    who.push_back(i);
                    right.push_back(take);
                    at[i] += take;
                }
                for (auto n = entries.size(); n > 1; --n) {
                    auto other = below(static_cast<uint32_t>(n));
                    std::swap(entries[n - 1], entries[other]);
                    std::swap(who[n - 1], who[other]);
                    std::swap(right[n - 1], right[other]);
                }
                if (entries.empty()) continue;
                auto got = supply.call(entries, below(supply.offers[0]));
                for (size_t n = 0; n < got.size(); ++n) {
                    auto unread = std::min(entries[n].appended() - entries[n].want, right[n]);
                    same(check, texts[who[n]], at[who[n]] - right[n] + unread, slice(got[n], 0, right[n] - unread),
                         "in a mixed batch");
                }
            }
        }
    }

    void stores() {
        auto &check = begin("stores");
        Words words(8192);
        auto count = supply.extras ? supply.extras(words.data(), words.size()) : 0;
        auto first = count < 3 ? count : 3 + size_t{words[2]};
        if (count < first + 3 || !words[first + 1]) return;
        auto store = words[first], places = std::min(words[first + 1], 6u);
        for (uint32_t s = 0; s < supply.sequences; ++s) {
            auto &text = texts[s % texts.size()];
            supply.call({part(text, s, 0, size(text))});
        }
        for (int round = 0; round < 60; ++round) {
            std::vector<Entry> entries;
            Words notes;
            auto spot = [&] { notes.insert(notes.end(), {store, below(places + 1)}); };
            for (auto n = below(4); n; --n) {
                notes.push_back(1);
                if (below(2)) notes.insert(notes.end(), {0, below(supply.sequences)});
                else spot();
                spot();
            }
            std::vector<uint32_t> who;
            for (uint32_t s = 0; s < supply.sequences; ++s) {
                if (below(2)) continue;
                auto &text = texts[below(static_cast<uint32_t>(texts.size()))];
                auto end = between(1, size(text));
                auto entry = part(text, s, 0, end);
                entry.want = between(1, end);
                auto query = static_cast<uint32_t>(entries.size());
                for (auto n = below(4); n; --n) {
                    notes.insert(notes.end(), {2, query});
                    spot();
                }
                if (below(2)) {
                    notes.insert(notes.end(), {3, query});
                    spot();
                }
                who.push_back(static_cast<uint32_t>(&text - texts.data()));
                entries.push_back(entry);
            }
            if (!below(4)) notes.push_back(4);
            if (!below(8)) notes.insert(notes.end(), {9, 9, 9});
            if (entries.empty() || notes.empty()) continue;
            auto got = supply.call(entries, below(supply.offers[0]), true, notes);
            for (size_t n = 0; n < got.size(); ++n)
                same(check, texts[who[n]], entries[n].appended() - entries[n].want, got[n], "beside notes for a store");
        }
    }

    void shares() {
        auto &check = begin("shares");
        if (!supply.told[0]) return;
        struct Held {
            uint32_t text, good, length;
        };
        std::vector<Held> held(supply.sequences, {0, 0, 0});
        std::vector<Entry> given;
        for (uint32_t s = 0; s < supply.sequences; ++s) given.push_back({s, s, 0, {}});
        given.push_back(part(texts[0], 0, 0, 1));
        supply.call(given);
        held[0] = {0, 1, 1};
        Words words(8192);
        auto count = supply.extras ? supply.extras(words.data(), words.size()) : 0;
        auto first = count < 3 ? count : 3 + size_t{words[2]};
        bool stores = count >= first + 3 && words[first + 1];
        size_t full = 0, both = 0;
        for (int round = 0; round < 400; ++round) {
            auto next = held;
            std::vector<Entry> entries;
            std::vector<uint32_t> who, order(supply.sequences);
            std::vector<bool> named(supply.sequences), source(supply.sequences);
            for (uint32_t s = 0; s < supply.sequences; ++s) order[s] = s;
            std::shuffle(order.begin(), order.end(), random);
            auto sum = [&] {
                size_t total = 0;
                for (uint32_t s = 0; s < supply.sequences; ++s) total += supply.takes(next[s].length);
                return total;
            };
            bool grows = false, cuts = false;
            auto cut = std::find_if(order.begin(), order.end(), [&](auto s) { return supply.takes(held[s].length) > supply.takes(1) && held[s].good; });
            if (cut != order.end() && below(4)) std::iter_swap(order.begin(), cut);
            else cut = order.end();
            auto grow = std::find_if(order.begin() + 1, order.end(), [&](auto s) {
                return held[s].length && held[s].good < size(texts[held[s].text]) && size(texts[held[s].text]) > supply.takes(held[s].length);
            });
            bool pair = cut != order.end() && grow != order.end();
            if (pair) std::iter_swap(order.begin() + 1, grow);
            for (auto s : order) {
                bool cutting = pair && s == order[0], growing = pair && s == order[1];
                if (named[s] || !(cutting || growing || below(3))) continue;
                auto from = cutting || growing || below(3) ? s : below(supply.sequences);
                if (!named[from] && !next[from].length) from = s;
                auto keep = held[from].length ? between(0, held[from].good) : 0;
                if (cutting) keep = std::min(keep, static_cast<uint32_t>(supply.takes(held[s].length) - supply.takes(1) - 1));
                if (growing) keep = held[s].good;
                if (keep == size(texts[held[from].text])) --keep;
                auto text = keep ? held[from].text : below(static_cast<uint32_t>(texts.size()));
                auto before = next[s];
                next[s] = {text, keep + 1, keep + 1};
                named[s] = true;
                while (sum() > supply.told[0]) {
                    auto other = below(supply.sequences);
                    if (!named[other] && !source[other] && other != from) next[other].length = 0;
                    if (std::none_of(order.begin(), order.end(), [&](auto o) { return !named[o] && !source[o] && o != from && next[o].length; })) break;
                }
                if (sum() > supply.told[0]) {
                    next[s] = before;
                    named[s] = false;
                    continue;
                }
                while (next[s].length < size(texts[text]) && !cutting && (growing || below(std::max(24u, 2 * supply.told[1])))) {
                    ++next[s].length;
                    if (sum() > supply.told[0]) {
                        --next[s].length;
                        break;
                    }
                }
                next[s].good = next[s].length;
                for (auto more = cutting || below(3) ? 0 : between(1, 9); more && next[s].length < supply.length; --more) {
                    ++next[s].length;
                    if (sum() > supply.told[0]) {
                        --next[s].length;
                        break;
                    }
                }
                source[from] = true;
                grows |= supply.takes(next[s].length) > supply.takes(held[s].length);
                cuts |= supply.takes(next[s].length) < supply.takes(held[s].length);
                auto entry = part(texts[text], s, keep, next[s].good);
                entry.source = from;
                auto guesses = wrong(texts[text], next[s].good, next[s].length - next[s].good);
                entry.tokens.insert(entry.tokens.end(), guesses.begin(), guesses.end());
                entry.want = between(1, entry.appended());
                entries.push_back(entry);
                who.push_back(text);
            }
            if (entries.empty()) continue;
            for (auto n = entries.size(); n > 1; --n) {
                auto other = below(static_cast<uint32_t>(n));
                std::swap(entries[n - 1], entries[other]);
                std::swap(who[n - 1], who[other]);
            }
            full += sum() == supply.told[0];
            both += sum() == supply.told[0] && grows && cuts;
            std::vector<Entry> all;
            for (uint32_t s = 0; s < supply.sequences; ++s)
                if (held[s].length && !next[s].length) all.push_back({s, s, 0, {}});
            auto gone = static_cast<uint32_t>(all.size());
            all.insert(all.end(), entries.begin(), entries.end());
            Words notes;
            for (uint32_t n = 0; stores && n < 3; ++n) {
                notes.insert(notes.end(), {1, 0, below(supply.sequences), words[first], below(words[first + 1])});
                auto query = gone + below(static_cast<uint32_t>(entries.size()));
                if (!all[query].keep) notes.insert(notes.end(), {2, query, words[first], below(words[first + 1])});
                notes.insert(notes.end(), {3, gone + below(static_cast<uint32_t>(entries.size())), words[first], below(words[first + 1])});
            }
            auto got = supply.call(all, below(supply.offers[0]), true, notes);
            for (size_t n = 0; n < entries.size(); ++n) {
                auto &now = next[entries[n].sequence];
                auto from = now.length - entries[n].want;
                if (from < now.good) same(check, texts[who[n]], from, slice(got[gone + n], 0, now.good - from), "in shared memory");
            }
            held = next;
        }
        printf("shares %u tokens in steps of %u: %zu calls left it full, and in %zu of them some texts grew and others shrank\n", supply.told[0], supply.told[1], full, both);
        if (!supply.roomy()) check.expect(both, "the memory was never full");
    }

    void apart() {
        chunks();
        rollback();
        reuse();
        idle();
        forks();
        draws();
        wants();
        modes();
        batches();
        stores();
    }

    void waits(const Words &given) {
        auto &check = begin("waits");
        size_t early = 0;
        for (uint32_t s = 0; s < texts.size(); ++s) {
            auto &text = texts[s], &plain = texts[(s + 1) % texts.size()];
            auto entry = part(text, s, 0, size(text)), beside = part(plain, (s + 1) % supply.sequences, 0, size(plain));
            entry.settings = given;
            entry.want = 1 + s % size(text);
            Words got{CALLABLE_AGAIN};
            for (int turn = 0; turn < 1000 && got[0] == CALLABLE_AGAIN; ++turn) {
                auto both = supply.call({beside, entry});
                same(check, plain, 0, both[0], "beside an entry that is not ready");
                got = both[1];
                early += got[0] == CALLABLE_AGAIN;
            }
            check.expect(got[0] != CALLABLE_AGAIN, "an entry is never ready");
            check.expect(got == supply.call({entry})[0], "an entry that was not ready answers otherwise later");
        }
        check.expect(early, "every entry was ready at once");
    }

    void settings(const Words &given) {
        auto &check = begin("settings");
        size_t other = 0;
        for (uint32_t s = 0; s < texts.size(); ++s) {
            auto beside = (s + 1) % supply.sequences;
            Text text{slice(texts[s].tokens, 0, texts[s].prompt), {}, texts[s].prompt};
            auto entry = [&](uint32_t from, uint32_t to) {
                auto e = part(text, s, from, to);
                e.settings = given;
                return e;
            };
            text.answers = supply.call({entry(0, text.prompt)})[0];
            while (text.tokens.size() < size(texts[s])) {
                auto keep = size(text);
                text.tokens.push_back(std::min(text.answers.back(), supply.vocabulary - 1));
                text.answers.push_back(supply.call({entry(keep, keep + 1)})[0][0]);
            }
            same(check, text, 0, supply.call({entry(0, size(text))})[0], "the same settings in one call");
            for (uint32_t at = 0; at < size(text);) {
                auto to = std::min(size(text), at + between(1, 9));
                auto &plain = texts[(s + 1) % texts.size()];
                auto got = supply.call({part(plain, beside, 0, size(plain)), entry(at, to)}, below(supply.offers[0]));
                same(check, plain, 0, got[0], "without settings beside others");
                same(check, text, at, got[1], "the same settings in pieces beside others");
                at = to;
            }
            for (uint32_t at = text.prompt, from = 0; at < size(text) && supply.offers[1];) {
                auto e = entry(from, at);
                e.draw = between(1, std::min(supply.offers[1], size(text) - at));
                drawn(check, text, from, supply.call({e})[0], "drawn under the same settings");
                from = at + e.draw;
                at = from + 1;
            }
            auto plain = supply.call({part(text, s, 0, size(text))})[0];
            for (size_t i = 0; i < plain.size(); ++i) other += plain[i] != text.answers[i];
            same(check, text, size(text) - 1, supply.call({entry(size(text) - 1, size(text))})[0], "a sequence goes on under other settings");
        }
        check.expect(other, "the settings change nothing");
    }

    void illegal() {
        auto &check = begin("illegal");
        auto &a = texts[0], &b = texts[1];
        auto half = size(b) / 2;
        supply.call({part(a, 0, 0, half)});
        Entry bad{1, 1, 0, {b.tokens[0], supply.vocabulary, b.tokens[1]}};
        auto got = supply.call({bad, part(a, 0, half, size(a))}, 0, false);
        check.expect(got[0][0] == CALLABLE_FAILED, "a token outside the vocabulary was accepted");
        if (got[1][0] != CALLABLE_FAILED) same(check, a, half, got[1], "beside a failed entry");
        whole(check, b, 1, "a failed sequence started afresh");
        for (uint32_t draw : {0u, 1u}) {
            Entry greedy{1, 1, 0, {b.tokens[0]}, draw, draw ? 1u : 2u};
            check.expect(supply.call({greedy}, 0, false)[0][0] == CALLABLE_FAILED, "an unlawful want was accepted");
        }
    }
};

struct Planned : Entry {
    bool named = false;
};

[[noreturn]] void stop(const char *why) {
    fprintf(stderr, "%s\n", why);
    _exit(1);
}

struct Flight : Dice {
    const char *library;
    const std::string &config, &reference;
    const Words &settings;
    Supply supply;
    uint32_t block = 0, groups = 1;
    std::vector<std::vector<Planned>> calls = {};
    std::vector<size_t> starts{0};

    void plan(bool failing) {
        constexpr uint32_t drawn = 3;
        const uint32_t longest = block + 12;
        const uint32_t sizes[] = {1, 1, 2, 3, longest};
        std::vector<std::vector<bool>> held(supply.sequences);
        std::vector<Words> members(groups);
        for (uint32_t s = 0; s < supply.sequences; ++s) members[s % groups].push_back(s);
        auto orders = members;
        for (int call = 0; call < 200; ++call) {
            std::vector<Planned> entries;
            const uint32_t group = groups > 1 ? below(groups) : 0;
            const auto &near = members[group];
            auto &order = orders[group];
            const auto there = static_cast<uint32_t>(order.size());
            const auto before = held;
            const bool ahead = block && below(2), draws = !ahead && !below(4);
            for (uint32_t i = there; i > 1; --i) std::swap(order[i - 1], order[below(i)]);
            for (uint32_t i = 0, count = between(1, there); i < count; ++i) {
                Planned entry;
                entry.sequence = order[i];
                if (auto &own = before[order[i]]; ahead && !own.empty() && own.back() && own.size() < supply.length) {
                    entry.source = order[i];
                    entry.keep = static_cast<uint32_t>(own.size());
                    entry.tokens = {0};
                    entry.want = 1;
                    entry.named = true;
                    held[order[i]].push_back(true);
                    entries.push_back(entry);
                }
                if (ahead) continue;
                entry.source = below(4) ? order[i] : near[below(there)];
                auto &asked = before[entry.source];
                auto whole = static_cast<uint32_t>(asked.size());
                const uint32_t keeps[] = {0, whole, whole, between(0, whole)};
                entry.keep = keeps[below(4)];
                if (entry.keep + longest + drawn > supply.length) entry.keep = 0;
                for (auto n = sizes[below(5)]; n; --n) entry.tokens.push_back(below(supply.vocabulary));
                if (draws && below(2)) entry.draw = between(1, drawn);
                if (block && below(2)) {
                    auto end = (entry.keep + entry.appended()) / block * block;
                    if (end >= entry.appended() && end - entry.appended() <= whole) entry.keep = end - entry.appended();
                }
                if (!below(4)) entry.want = between(entry.draw + 1, entry.appended());
                entry.named = entry.keep && (failing || asked[entry.keep - 1]) && below(2);
                if (below(2)) entry.settings = settings;
                std::vector<bool> now(asked.begin(), asked.begin() + entry.keep);
                now.resize(entry.keep + entry.appended() - entry.wanted(), false);
                now.resize(entry.keep + entry.appended(), true);
                held[entry.sequence] = now;
                entries.push_back(entry);
            }
            if (entries.empty()) continue;
            starts.push_back(starts.back() + total(entries));
            calls.push_back(entries);
        }
    }

    static size_t total(const std::vector<Planned> &entries) { return wanted({entries.begin(), entries.end()}); }

    void alone(uint32_t *answers) {
        std::vector<Words> known(supply.sequences);
        for (auto &call : calls) {
            std::vector<Entry> entries(call.begin(), call.end());
            for (size_t i = 0; i < call.size(); ++i)
                if (call[i].named) entries[i].tokens[0] = known[call[i].source][call[i].keep - 1];
            auto before = known;
            auto got = supply.call(entries);
            for (size_t i = 0; i < call.size(); ++i) {
                auto &now = known[call[i].sequence] = slice(before[call[i].source], 0, call[i].keep);
                now.resize(call[i].keep + call[i].appended() - call[i].wanted(), unwritten);
                now.insert(now.end(), got[i].begin(), got[i].end());
                answers = std::copy(got[i].begin(), got[i].end(), answers);
            }
        }
        if (supply.form.wrong) stop(supply.form.first.c_str());
    }

    template <class Call> bool guessed(const Call &call, const Words &report) const {
        std::vector<bool> told(call.size());
        for (size_t at = 0; at < report.size() && (at || report[0] == 5);) {
            if (report.size() - at < 4 || report[at] != 5) return false;
            size_t query = report[at + 1], from = report[at + 2], tokens = report[at + 3];
            if (query >= call.size() || told[query] || !tokens || tokens > report.size() - at - 4) return false;
            size_t end = call[query].keep + call[query].appended();
            if (from > end + 1 || from + call[query].wanted() < end + 2) return false;
            auto first = report.begin() + static_cast<ptrdiff_t>(at + 4), last = first + static_cast<ptrdiff_t>(tokens);
            if (std::any_of(first, last, [&](auto w) { return w >= supply.vocabulary; })) return false;
            told[query] = true;
            at += 4 + tokens;
        }
        return true;
    }

    void together(uint32_t *answers, size_t window) {
        uint32_t later = 0;
        if (!supply.begin || !supply.submit || !supply.collect) stop("the library has no functions for work in flight");
        auto watch = supply.begin(&later);
        if (watch < 0 || !later) stop("it cannot name later tokens");
        std::vector<bool> seen(calls.size());
        size_t oldest = 0, early = 0;
        for (size_t sent = 0, done = 0; done < calls.size();) {
            if (sent < std::min(calls.size(), done + window)) {
                std::vector<Entry> entries(calls[sent].begin(), calls[sent].end());
                for (size_t i = 0; i < entries.size(); ++i)
                    if (calls[sent][i].named) entries[i].tokens[0] = CALLABLE_LATER + entries[i].keep;
                auto batch = flat(entries);
                if (supply.submit(static_cast<uint32_t>(sent), 0, batch.data(), batch.size(), wanted(entries))) stop("the callable died");
                ++sent;
                continue;
            }
            uint32_t ticket = 0, count = 0;
            Words got(1 << 14);
            auto state = supply.collect(&ticket, &count, got.data(), got.size());
            if (state == CALLABLE_ANSWER) {
                if (ticket >= sent || seen[ticket]) stop("an answer to no open call");
                auto own = starts[ticket + 1] - starts[ticket];
                if (count < own || count > got.size()) stop("a call with another number of answers");
                std::copy_n(got.begin(), own, answers + starts[ticket]);
                if (!guessed(calls[ticket], slice(got, own, count))) stop("guesses that nobody can use");
                early += ticket != oldest;
                seen[ticket] = true;
                while (oldest < seen.size() && seen[oldest]) ++oldest;
                ++done;
            } else if (state) {
                stop("the callable died");
            } else {
                pollfd event{watch, POLLIN, 0};
                if (poll(&event, 1, 60000) <= 0) stop("no answer came");
            }
        }
        fprintf(stderr, "%zu calls answered before an older one\n", early);
    }

    template <class Work> bool apart(const std::string &config, uint32_t *answers, Work work) {
        std::fill_n(answers, starts.back(), unwritten);
        fflush(stdout);
        auto child = fork();
        if (!child) {
            alarm(300);
            if (auto why = supply.load(library)) stop(why);
            if (!supply.opens(config)) stop("it did not open");
            work(answers);
            _exit(supply.close() ? 1 : 0);
        }
        int status = 1;
        return child > 0 && waitpid(child, &status, 0) == child && !status;
    }

    bool leaves() {
        plan(false);
        Words unread(starts.back());
        return apart(config, unread.data(), [&](uint32_t *) {
            uint32_t later = 0, ticket = 0, count = 0;
            auto batch = flat({calls[0].begin(), calls[0].begin() + 1});
            Words got(4096);
            auto watch = supply.begin(&later);
            for (uint32_t i = 0; i < 2; ++i)
                if (supply.submit(i, 0, batch.data(), batch.size(), calls[0][0].wanted())) stop("the callable died");
            for (int i = 0; i < 20; ++i) {
                pollfd event{watch, POLLIN, 0};
                poll(&event, 1, 50);
                if (supply.collect(&ticket, &count, got.data(), got.size())) stop("an answer or an end came while it starts");
            }
            alarm(2);
        });
    }

    bool agrees(bool failing) {
        plan(failing);
        auto size = starts.back();
        auto room = mmap(nullptr, 2 * size * sizeof(uint32_t), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
        if (room == MAP_FAILED) return false;
        auto one = static_cast<uint32_t *>(room), many = one + size;
        bool good = apart(reference, one, [&](auto answers) { alone(answers); });
        good = good && failing == (std::find(one, one + size, CALLABLE_FAILED) != one + size);
        for (size_t window : {calls.size(), size_t{2}}) {
            bool ended = apart(config, many, [&](auto answers) { together(answers, window); });
            size_t wrong = 0, first = size;
            for (size_t i = size; i--;)
                if (one[i] != many[i]) ++wrong, first = i;
            bool same = ended && good && !wrong;
            printf("%-4s flight %zu calls, up to %zu at once", same ? "ok" : "FAIL", calls.size(), window);
            if (ended && wrong) {
                auto call = std::upper_bound(starts.begin(), starts.end(), first) - starts.begin() - 1;
                printf(": %zu of %zu answers differ, the first in call %td: got %u, expected %u", wrong, size, call, many[first], one[first]);
            }
            putchar('\n');
            good = good && same;
        }
        return good;
    }
};

int usage() {
    fprintf(stderr, "check [--allow COUNT] [--illegal] [--settings WORDS [--waits]] LIBRARY CONFIG SEQUENCES LENGTH VOCABULARY\n"
                    "check --flight [--failing] [--block TOKENS] [--groups COUNT] [--settings WORDS] [--against CONFIG] LIBRARY CONFIG SEQUENCES LENGTH VOCABULARY\n"
                    "check --leave LIBRARY CONFIG SEQUENCES LENGTH VOCABULARY\n");
    return 2;
}
}

int main(int count, char **words) {
    size_t allowed = 0;
    uint32_t block = 0, groups = 1;
    Words settings;
    bool illegal = false, waits = false, flight = false, failing = false, leave = false;
    const char *against = nullptr;
    int at = 1;
    for (; at < count && !strncmp(words[at], "--", 2); ++at) {
        if (!strcmp(words[at], "--illegal")) illegal = true;
        else if (!strcmp(words[at], "--waits")) waits = true;
        else if (!strcmp(words[at], "--flight")) flight = true;
        else if (!strcmp(words[at], "--failing")) failing = true;
        else if (!strcmp(words[at], "--leave")) leave = true;
        else if (!strcmp(words[at], "--settings") && at + 1 < count) {
            std::istringstream text(words[++at]);
            settings.assign(std::istream_iterator<uint32_t>(text), {});
        }
        else if (!strcmp(words[at], "--against") && at + 1 < count) against = words[++at];
        else if (!strcmp(words[at], "--block") && at + 1 < count) block = static_cast<uint32_t>(strtoul(words[++at], nullptr, 10));
        else if (!strcmp(words[at], "--groups") && at + 1 < count) groups = static_cast<uint32_t>(strtoul(words[++at], nullptr, 10));
        else if (!strcmp(words[at], "--allow") && at + 1 < count) allowed = strtoul(words[++at], nullptr, 10);
        else return usage();
    }
    if (count - at != 5) return usage();
    uint32_t limits[3];
    for (int i = 0; i < 3; ++i) limits[i] = static_cast<uint32_t>(strtoul(words[at + 2 + i], nullptr, 10));
    if (limits[0] < 3 || limits[1] < 16 || limits[2] < 2) {
        fprintf(stderr, "use at least 3 sequences, 16 tokens and a vocabulary of 2\n");
        return 2;
    }
    if (!groups || groups > limits[0]) return usage();
    std::ifstream file(words[at + 1], std::ios::binary), other(against ? against : words[at + 1], std::ios::binary);
    std::string config{std::istreambuf_iterator<char>(file), {}}, reference{std::istreambuf_iterator<char>(other), {}};
    if (!file || !other) {
        fprintf(stderr, "the configuration cannot be read\n");
        return 2;
    }
    Supply supply{limits[0], limits[1], limits[2]};
    supply.waits = waits;
    if (flight) return Flight{{}, words[at], config, reference, settings, supply, block, groups}.agrees(failing) ? 0 : 1;
    if (leave) return Flight{{}, words[at], config, reference, settings, supply}.leaves() ? 0 : 1;
    if (auto why = supply.load(words[at])) {
        fprintf(stderr, "%s\n", why);
        return 2;
    }
    Check open{"open", 0, 0, {}}, close{"close", 0, 0, {}};
    open.expect(supply.opens(config), "it did not open");
    if (!open.wrong) open.expect(supply.offers[0] && supply.offers[0] != unwritten && supply.offers[1] != unwritten,
                                 "the offers were not written");
    Trial trial{{}, supply, {}, {}};
    trial.checks.reserve(16);
    if (!open.wrong) {
        printf("offers %u modes and %u drawn tokens\n", supply.offers[0], supply.offers[1]);
        if (supply.memory && supply.memory(supply.told, 2) < 2) supply.told[0] = 0, supply.told[1] = 1;
        trial.reference();
        trial.shares();
        if (supply.roomy()) trial.apart();
        else printf("the memory is too small for the checks at full length\n");
        if (supply.waits) trial.waits(settings);
        if (supply.roomy() && !settings.empty()) trial.settings(settings);
        if (supply.roomy() && illegal) trial.illegal();
        close.expect(!supply.close(), "it reported a failure");
        close.expect(waitpid(-1, nullptr, WNOHANG) < 0, "it left a child process");
    }
    bool good = true;
    auto report = [&](const Check &check, size_t allowance) {
        const char *verdict = !check.compared ? "skip" : check.wrong > allowance ? "FAIL" : check.wrong ? "near" : "ok";
        good &= check.wrong <= allowance;
        printf("%-4s %-9s %zu of %zu differ%s%s\n", verdict, check.name.c_str(), check.wrong, check.compared,
               check.wrong ? ": " : "", check.first.c_str());
    };
    report(open, 0);
    for (auto &check : trial.checks) report(check, check.name == "illegal" ? 0 : allowed);
    report(supply.answered, 0);
    report(supply.form, 0);
    report(close, 0);
    return good ? 0 : 1;
}
