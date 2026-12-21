#include "stream.h"
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <mutex>

namespace {
using Descriptor = std::array<uint8_t, 68>;
using Handle = std::array<uint8_t, 32>;
constexpr uint32_t failed = UINT32_MAX;
#include "binding.h"
constexpr Handle blank{};

struct Backend {
    ggml_log_callback previous = nullptr;
    void *opaque = nullptr;

    Backend() {
        llama_backend_init();
        llama_log_get(&previous, &opaque);
        llama_log_set([](ggml_log_level, const char *, void *) {}, nullptr);
    }
    ~Backend() {
        llama_backend_free();
        llama_log_set(previous, opaque);
    }
};

struct Session {
    llama_context_ptr ctx;
    llama_batch_ext_ptr batch;
    Handle key{};
    uint32_t next = 0;

    bool start(llama_model *model) {
        auto p = llama_context_default_params();
        p.n_ctx = window;
        p.n_batch = p.n_ubatch = p.n_seq_max = 1;
        p.n_threads = p.n_threads_batch = 6;
        p.offload_kqv = p.op_offload = false;
        ctx.reset(llama_init_from_model(model, p));
        if (!ctx || llama_n_ctx_seq(ctx.get()) < window || !llama_get_memory(ctx.get())) return false;
        batch.reset(llama_batch_ext_init(ctx.get()));
        return bool(batch);
    }

    uint32_t step(uint32_t token, uint32_t pos, uint32_t logits, uint32_t vocab) {
        if (token >= vocab || pos >= window || (pos && pos != next) || logits > 1) return failed;
        next = 0;
        if (!pos) {
            llama_synchronize(ctx.get());
            llama_memory_clear(llama_get_memory(ctx.get()), true);
        }
        auto b = batch.get();
        llama_batch_ext_clear(b);
        auto idx = llama_batch_ext_add_token(b, 0, llama_token(token));
        llama_pos at = llama_pos(pos);
        if (idx < 0 || !llama_batch_ext_set_pos(b, idx, &at) ||
            !llama_batch_ext_set_output_logits(b, idx, logits != 0)) return failed;
        auto rc = llama_process(ctx.get(), LLAMA_PROCESS_TYPE_DECODE, b);
        llama_synchronize(ctx.get());
        if (rc) return failed;
        uint32_t best = 0;
        if (logits) {
            const float *values = llama_get_logits_ith(ctx.get(), -1);
            if (!values) return failed;
            for (uint32_t i = 0; i < vocab; ++i) {
                if (!std::isfinite(values[i])) return failed;
                if (values[i] > values[best]) best = i;
            }
        }
        next = pos + 1;
        return best;
    }
};

struct Runtime {
    Backend backend;
    llama_model_ptr model;
    uint32_t vocab = 0;
    std::array<std::unique_ptr<Session>, 2> sessions;

    bool load(prefetch::Stream &source) {
        for (unsigned i = 0; i < 4; ++i) vocab |= uint32_t(approved[64+i]) << (8*i);
        if (!vocab || vocab > INT32_MAX) return false;
        model = source.load();
        if (!model) return false;
        auto v = llama_model_get_vocab(model.get());
        return v && llama_vocab_n_tokens(v) == int32_t(vocab);
    }
};

std::mutex gate;
std::unique_ptr<Runtime> active;
using Serial = std::array<uint64_t, 2>;
constexpr Serial exhausted{UINT64_MAX, UINT64_MAX};
Serial serial{};

void rotate(Session &s, uint8_t *out) {
    if (++serial[0] == 0) ++serial[1];
    std::memcpy(s.key.data(), serial.data(), sizeof serial);
    std::memcpy(out, s.key.data(), s.key.size());
}

bool matches(const uint8_t *data, size_t bytes) {
    return data && bytes == approved.size() && !std::memcmp(data, approved.data(), bytes);
}
}

extern "C" uint32_t llm_init(const uint8_t *data, size_t bytes, uint8_t *state, size_t size) noexcept try {
    std::lock_guard<std::mutex> lock(gate);
    if (!state || size != blank.size() || std::memcmp(state, blank.data(), size) ||
        !matches(data, bytes) || serial == exhausted) return failed;
    std::unique_ptr<Runtime> fresh;
    if (!active) {
        prefetch::Stream source;
        if (!source.stage(approved.data(), shard_bytes)) return failed;
        fresh = std::make_unique<Runtime>();
        if (!fresh->load(source)) return failed;
    }
    auto &r = active ? *active : *fresh;
    for (auto &slot : r.sessions) {
        if (slot) continue;
        auto s = std::make_unique<Session>();
        if (!s->start(r.model.get())) return failed;
        rotate(*s, state);
        slot = std::move(s);
        if (fresh) active = std::move(fresh);
        return 0;
    }
    return failed;
} catch (...) { return failed; }

extern "C" uint32_t llm_step(const uint8_t *data, size_t bytes, uint8_t *state, size_t size,
                              uint32_t token, uint32_t pos, uint32_t logits) noexcept try {
    std::lock_guard<std::mutex> lock(gate);
    if (!active || !state || size != blank.size() || !matches(data, bytes) || serial == exhausted) return failed;
    for (auto &slot : active->sessions) {
        if (!slot || std::memcmp(slot->key.data(), state, size)) continue;
        auto result = slot->step(token, pos, logits, active->vocab);
        if (result != failed) rotate(*slot, state);
        return result;
    }
    return failed;
} catch (...) { return failed; }

extern "C" uint32_t llm_retire(uint8_t *state, size_t size) noexcept try {
    std::lock_guard<std::mutex> lock(gate);
    if (!active || !state || size != blank.size()) return failed;
    for (auto &slot : active->sessions) {
        if (!slot || std::memcmp(slot->key.data(), state, size)) continue;
        llama_synchronize(slot->ctx.get());
        slot.reset();
        std::memset(state, 0, size);
        if (!active->sessions[0] && !active->sessions[1]) active.reset();
        return 0;
    }
    return failed;
} catch (...) { return failed; }
