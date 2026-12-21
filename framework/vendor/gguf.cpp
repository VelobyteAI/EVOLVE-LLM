#include <llama-cpp.h>
#include <gguf.h>
#include <openssl/evp.h>
#include <array>
#include <cerrno>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <memory>
#include <mutex>
#include <optional>
#include <sys/stat.h>
#include <unistd.h>

namespace {
using Descriptor = std::array<uint8_t, 68>;
using Handle = std::array<uint8_t, 32>;
constexpr uint32_t failed = UINT32_MAX;
#include "binding.h"
constexpr Handle blank{};

struct File {
    int fd = -1;
    char path[48] = {};

    File() = default;
    File(const File &) = delete;
    File &operator=(const File &) = delete;
    ~File() { if (fd >= 0) close(fd); }

    bool verify(const char *name, const uint8_t *expected) {
        fd = open(name, O_RDONLY | O_CLOEXEC | O_NONBLOCK);
        struct stat st{};
        if (fd < 0 || fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size <= 0) return false;
        int n = std::snprintf(path, sizeof path, "/proc/self/fd/%d", fd);
        if (n <= 0 || size_t(n) >= sizeof path) return false;
        std::unique_ptr<EVP_MD_CTX, decltype(&EVP_MD_CTX_free)> hash(EVP_MD_CTX_new(), EVP_MD_CTX_free);
        if (!hash || EVP_DigestInit_ex(hash.get(), EVP_sha256(), nullptr) != 1) return false;
        auto buf = std::make_unique<uint8_t[]>(1 << 20);
        for (;;) {
            ssize_t count = read(fd, buf.get(), 1 << 20);
            if (count < 0 && errno == EINTR) continue;
            if (count == 0) break;
            if (count < 0 || EVP_DigestUpdate(hash.get(), buf.get(), size_t(count)) != 1) return false;
        }
        Handle digest{};
        unsigned size = 0;
        return EVP_DigestFinal_ex(hash.get(), digest.data(), &size) == 1 &&
               size == digest.size() && !std::memcmp(expected, digest.data(), size);
    }

    bool ordered(size_t index, size_t count) const {
        std::unique_ptr<gguf_context, decltype(&gguf_free)> meta(
            gguf_init_from_file(path, {true, nullptr}), gguf_free);
        if (!meta) return false;
        auto no = gguf_find_key(meta.get(), "split.no");
        auto total = gguf_find_key(meta.get(), "split.count");
        if (no < 0 && total < 0) return count == 1;
        return no >= 0 && total >= 0 &&
               gguf_get_kv_type(meta.get(), no) == GGUF_TYPE_UINT16 &&
               gguf_get_kv_type(meta.get(), total) == GGUF_TYPE_UINT16 &&
               gguf_get_val_u16(meta.get(), no) == index &&
               gguf_get_val_u16(meta.get(), total) == count;
    }
};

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
        if (!pos) llama_memory_clear(llama_get_memory(ctx.get()), true);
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
    File files[2];
    std::optional<Backend> backend;
    llama_model_ptr model;
    Descriptor descriptor{};
    uint32_t vocab = 0;
    std::array<std::unique_ptr<Session>, 2> sessions;

    bool load(const uint8_t *data) {
        std::memcpy(descriptor.data(), data, descriptor.size());
        for (unsigned i = 0; i < 4; ++i) vocab |= uint32_t(data[64+i]) << (8*i);
        if (!vocab || vocab > INT32_MAX) return false;
        size_t count = std::memcmp(data + 32, blank.data(), 32) ? 2 : 1;
        if (!files[0].verify("model.gguf", data)) return false;
        if (count == 2 && !files[1].verify("table.gguf", data + 32)) return false;
        backend.emplace();
        for (size_t i = 0; i < count; ++i) if (!files[i].ordered(i, count)) return false;
        const char *paths[] = {files[0].path, files[1].path};
        auto p = llama_model_default_params();
        p.n_gpu_layers = 0;
        p.load_mode = LLAMA_LOAD_MODE_MMAP;
        p.lazy_mode = LLAMA_LAZY_MODE_AUTO;
        p.use_extra_bufts = false;
        model.reset(llama_model_load_from_splits(paths, count, p));
        if (!model) return false;
        auto v = llama_model_get_vocab(model.get());
        return v && llama_vocab_n_tokens(v) == int32_t(vocab);
    }
};

std::mutex gate;
std::unique_ptr<Runtime> active;
uint64_t serial = 0;

void rotate(Session &s, uint8_t *out) {
    ++serial;
    std::memcpy(s.key.data(), &serial, sizeof serial);
    std::memcpy(out, s.key.data(), s.key.size());
}

bool matches(const uint8_t *data, size_t bytes) {
    return data && bytes == active->descriptor.size() &&
           !std::memcmp(data, active->descriptor.data(), bytes);
}
}

extern "C" uint32_t llm_init(const uint8_t *data, size_t bytes, uint8_t *state, size_t size) noexcept try {
    std::lock_guard<std::mutex> lock(gate);
    if (!state || size != blank.size() || std::memcmp(state, blank.data(), size) ||
        !data || bytes != approved.size() || std::memcmp(data, approved.data(), bytes) ||
        serial == UINT64_MAX) return failed;
    std::unique_ptr<Runtime> fresh;
    if (!active) {
        fresh = std::make_unique<Runtime>();
        if (!fresh->load(data)) return failed;
    } else if (!matches(data, bytes)) return failed;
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
    if (!active || !state || size != blank.size() || !matches(data, bytes) || serial == UINT64_MAX) return failed;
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
