#include "callable.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dlfcn.h>
#include <fstream>
#include <iterator>
#include <random>
#include <string>
#include <sys/wait.h>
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

struct Supply {
    decltype(&callable_open) open;
    decltype(&callable_step) step;
    decltype(&callable_close) close;
    decltype(&callable_extras) extras;
    uint32_t sequences, length, vocabulary;
    uint32_t offers[2] = {unwritten, unwritten};
    Check form{"form", 0, 0, {}};
    Check answered{"answered", 0, 0, {}};

    std::vector<Words> call(const std::vector<Entry> &entries, uint32_t mode = 0, bool lawful = true, const Words &notes = {}) {
        Words batch;
        size_t total = 0;
        for (auto &e : entries) {
            batch.insert(batch.end(), {e.sequence, e.source, e.keep, static_cast<uint32_t>(e.tokens.size()), e.draw,
                                       e.wanted()});
            batch.insert(batch.end(), e.tokens.begin(), e.tokens.end());
            total += e.wanted();
        }
        if (!notes.empty()) {
            batch.push_back(UINT32_MAX);
            batch.insert(batch.end(), entries.size(), 0);
            batch.insert(batch.end(), notes.begin(), notes.end());
        }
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
                [&](auto w) { return w < vocabulary || w == CALLABLE_FAILED; }), "an answer is outside the vocabulary");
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

struct Trial {
    Supply &supply;
    std::mt19937 random{20260101};
    std::vector<Text> texts;
    std::vector<Check> checks;

    uint32_t below(uint32_t n) { return static_cast<uint32_t>(random() % n); }
    uint32_t between(uint32_t low, uint32_t high) { return low + below(high - low + 1); }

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
        if (from < text.tokens.size() && guesses[0] == text.tokens[from])
            guesses[0] = (guesses[0] + 1) % supply.vocabulary;
        return guesses;
    }

    Check &begin(const char *name) {
        checks.push_back({name, 0, 0, {}});
        return checks.back();
    }

    void reference() {
        uint32_t count = std::min(supply.sequences - 1, 8u);
        for (uint32_t s = 0; s < count; ++s) {
            uint32_t size = s ? between(supply.length / 2, supply.length) : supply.length;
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
        Words words(1024);
        auto count = supply.extras ? supply.extras(words.data(), words.size()) : 0;
        if (count < 5 || !words[3]) return;
        auto store = words[2], places = std::min(words[3], 6u);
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

int usage() {
    fprintf(stderr, "check [--allow COUNT] [--illegal] LIBRARY CONFIG SEQUENCES LENGTH VOCABULARY\n");
    return 2;
}
}

int main(int count, char **words) {
    size_t allowed = 0;
    bool illegal = false;
    int at = 1;
    for (; at < count && !strncmp(words[at], "--", 2); ++at) {
        if (!strcmp(words[at], "--illegal")) illegal = true;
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
    std::ifstream file(words[at + 1], std::ios::binary);
    std::string config{std::istreambuf_iterator<char>(file), {}};
    auto library = dlopen(words[at], RTLD_NOW | RTLD_LOCAL);
    if (!file || !library) {
        fprintf(stderr, "%s\n", library ? "the configuration cannot be read" : dlerror());
        return 2;
    }
    auto find = [&](const char *name) { return dlsym(library, name); };
    Supply supply{reinterpret_cast<decltype(&callable_open)>(find("callable_open")),
                  reinterpret_cast<decltype(&callable_step)>(find("callable_step")),
                  reinterpret_cast<decltype(&callable_close)>(find("callable_close")),
                  reinterpret_cast<decltype(&callable_extras)>(find("callable_extras")), limits[0], limits[1], limits[2]};
    if (!supply.open || !supply.step || !supply.close) {
        fprintf(stderr, "the library lacks one of the three functions\n");
        return 2;
    }
    Check open{"open", 0, 0, {}}, close{"close", 0, 0, {}};
    auto bytes = reinterpret_cast<const uint8_t *>(config.data());
    open.expect(!supply.open(bytes, config.size(), limits, 3, supply.offers, 2), "it did not open");
    if (!open.wrong) open.expect(supply.offers[0] && supply.offers[0] != unwritten && supply.offers[1] != unwritten,
                                 "the offers were not written");
    Trial trial{supply, {}, {}, {}};
    trial.random.seed(20260101);
    trial.checks.reserve(16);
    if (!open.wrong) {
        printf("offers %u modes and %u drawn tokens\n", supply.offers[0], supply.offers[1]);
        trial.reference();
        trial.chunks();
        trial.rollback();
        trial.reuse();
        trial.idle();
        trial.forks();
        trial.draws();
        trial.wants();
        trial.modes();
        trial.batches();
        trial.stores();
        if (illegal) trial.illegal();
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
