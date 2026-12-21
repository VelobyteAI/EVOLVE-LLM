#pragma once

#include <llama-cpp.h>
#include <gguf.h>
#include <openssl/evp.h>
#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <sys/mman.h>
#include <unistd.h>
#include <vector>

namespace {
namespace prefetch {
constexpr size_t block = 1024 * 1024;

struct Source {
    uint8_t *ptr = nullptr;
    size_t bytes = 0;
    size_t data = 0;
    size_t page = 0;
    enum : uint8_t { keep, discardable, discarded };
    std::vector<uint8_t> status;
    Source() = default;
    Source(const Source &) = delete;
    Source &operator=(const Source &) = delete;
    ~Source() { if (ptr) munmap(ptr, bytes); }

    bool stage(const uint8_t *expected, size_t length) {
        if (ptr || length < 24 || length > INT64_MAX / 4) return false;
        bytes = length;
        auto buffer = mmap(nullptr, bytes, PROT_READ | PROT_WRITE, MAP_ANONYMOUS | MAP_PRIVATE, -1, 0);
        if (buffer == MAP_FAILED) return false;
        if (!buffer) {
            munmap(buffer, bytes);
            return false;
        }
        ptr = static_cast<uint8_t *>(buffer);
        std::unique_ptr<EVP_MD_CTX, decltype(&EVP_MD_CTX_free)> hash(EVP_MD_CTX_new(), EVP_MD_CTX_free);
        if (!hash || EVP_DigestInit_ex(hash.get(), EVP_sha256(), nullptr) != 1) return false;
        for (size_t offset = 0; offset < bytes;) {
            auto n = read(STDIN_FILENO, ptr + offset, std::min(block, bytes - offset));
            if (n < 0 && errno == EINTR) continue;
            if (n <= 0 || EVP_DigestUpdate(hash.get(), ptr + offset, size_t(n)) != 1) return false;
            offset += size_t(n);
        }
        uint8_t digest[32]{};
        unsigned n = 0;
        if (EVP_DigestFinal_ex(hash.get(), digest, &n) != 1 || n != 32 || std::memcmp(digest, expected, 32)) return false;
        return mprotect(ptr, bytes, PROT_READ) == 0;
    }

    bool index(gguf_context *meta, int index, int count) {
        if (!meta || gguf_get_version(meta) != 3 || gguf_get_n_tensors(meta) <= 0) return false;
        auto no = gguf_find_key(meta, "split.no");
        auto total = gguf_find_key(meta, "split.count");
        if (no >= 0 || total >= 0 || count > 1) {
            if (no < 0 || total < 0 || gguf_get_kv_type(meta, no) != GGUF_TYPE_UINT16 ||
                gguf_get_kv_type(meta, total) != GGUF_TYPE_UINT16 ||
                gguf_get_val_u16(meta, no) != index || gguf_get_val_u16(meta, total) != count) return false;
        }
        auto p = sysconf(_SC_PAGESIZE);
        if (p <= 0 || size_t(p) > block || block % p) return false;
        page = size_t(p);
        status.resize(bytes / page + 1, keep);
        data = gguf_get_data_offset(meta);
        if (data >= bytes) return false;
        size_t offset = data;
        size_t align = gguf_get_alignment(meta);
        if (!align || align > page) return false;
        for (int64_t i = 0; i < gguf_get_n_tensors(meta); ++i) {
            auto len = gguf_get_tensor_size(meta, i);
            if (gguf_get_tensor_offset(meta, i) != offset - data || len > bytes - offset) return false;
            if (len > 4 * block) {
                auto left = (offset + 2 * block + page - 1) / page;
                auto right = (offset + len - 2 * block) / page;
                if (left < right) std::fill(status.begin() + left, status.begin() + right, discardable);
            }
            offset += (len + align - 1) / align * align;
            if (offset > bytes) return false;
        }
        return offset == bytes;
    }

    bool copy(char *out, size_t offset, size_t size) noexcept {
        if (!size || offset > bytes || size > bytes - offset) return false;
        if (std::memchr(status.data() + offset / page, discarded,
                        (offset + size - 1) / page - offset / page + 1)) return false;
        std::memcpy(out, ptr + offset, size);
        auto i = (offset + page - 1) / page;
        const auto stop = (offset + size) / page;
        while (i < stop) {
            if (status[i] != discardable) { ++i; continue; }
            auto start = i;
            while (i < stop && status[i] == discardable) status[i++] = discarded;
            size_t n = page * (i - start);
            if (madvise(ptr + page * start, n, MADV_DONTNEED)) return false;
        }
        return true;
    }
};

struct Stream {
    Source parts[2];
    int count = 0;
    std::vector<uint8_t> header, buffer;
    size_t pos = 0;
    size_t end = 0;
    bool error = false;

    bool stage(const uint8_t *data, const std::array<size_t, 2> &sizes) {
        constexpr uint8_t blank[32]{};
        count = sizes[1] ? 2 : 1;
        if ((count == 1) != (std::memcmp(data + 32, blank, 32) == 0)) return false;
        for (int i = 0; i < count; ++i) {
            if (!parts[i].stage(data + 32*i, sizes[i])) return false;
        }
        uint8_t extra;
        ssize_t n;
        do n = read(STDIN_FILENO, &extra, 1); while (n < 0 && errno == EINTR);
        return n == 0;
    }

    bool merge() {
        using Meta = std::unique_ptr<gguf_context, decltype(&gguf_free)>;
        Meta meta(gguf_init_from_buffer(parts[0].ptr, parts[0].bytes, {true, nullptr}), gguf_free);
        if (!parts[0].index(meta.get(), 0, count)) return false;
        size_t length = parts[0].bytes - parts[0].data;
        if (count == 2) {
            ggml_context *raw = nullptr;
            Meta second(gguf_init_from_buffer(parts[1].ptr, parts[1].bytes, {true, &raw}), gguf_free);
            std::unique_ptr<ggml_context, decltype(&ggml_free)> tensors(raw, ggml_free);
            if (!parts[1].index(second.get(), 1, count) || !tensors ||
                gguf_get_alignment(meta.get()) != gguf_get_alignment(second.get())) return false;
            auto first = gguf_get_n_tensors(meta.get());
            for (int64_t i = 0; i < gguf_get_n_tensors(second.get()); ++i) {
                const char *name = gguf_get_tensor_name(second.get(), i);
                if (gguf_find_tensor(meta.get(), name) >= 0) return false;
                auto t = ggml_get_tensor(raw, name);
                if (!t) return false;
                gguf_add_tensor(meta.get(), t);
                if (gguf_get_tensor_offset(meta.get(), first + i) != length + gguf_get_tensor_offset(second.get(), i)) return false;
            }
            length += parts[1].bytes - parts[1].data;
        }
        for (const char *k : {"split.count", "split.no", "split.tensors.count"}) gguf_remove_key(meta.get(), k);
        auto size = gguf_get_meta_size(meta.get());
        if (!size || size > INT64_MAX - length) return false;
        header.resize(size);
        gguf_get_meta_data(meta.get(), header.data());
        buffer.resize(block);
        end = header.size() + length;
        return true;
    }

    static int seek(void *opaque, off64_t *offset, int origin) noexcept {
        auto &s = *static_cast<Stream *>(opaque);
        auto base = origin == SEEK_END ? s.end : origin == SEEK_CUR ? s.pos : size_t{0};
        if (s.error || (origin != SEEK_SET && origin != SEEK_CUR && origin != SEEK_END) ||
            *offset < -off64_t(base) || *offset > off64_t(s.end - base)) {
            s.error = true;
            errno = EINVAL;
            return -1;
        }
        *offset += off64_t(base);
        s.pos = size_t(*offset);
        return 0;
    }

    static ssize_t pull(void *opaque, char *out, size_t n) noexcept {
        auto &s = *static_cast<Stream *>(opaque);
        n = std::min({n, block, s.end - s.pos});
        if (s.error) { errno = EIO; return -1; }
        if (!n) return 0;
        size_t off = s.pos;
        if (off < s.header.size()) {
            n = std::min(n, s.header.size() - off);
            std::memcpy(out, s.header.data() + off, n);
        } else {
            off -= s.header.size();
            auto *part = s.parts;
            if (off >= part->bytes - part->data) {
                off -= part->bytes - part->data;
                ++part;
            }
            off += part->data;
            n = std::min(n, part->bytes - off);
            if (!part->copy(out, off, n)) {
                s.error = true;
                errno = EIO;
                return -1;
            }
        }
        s.pos += n;
        return ssize_t(n);
    }

    struct Close { void operator()(FILE *f) const { std::fclose(f); } };
    std::unique_ptr<FILE, Close> open() {
        std::unique_ptr<FILE, Close> f(fopencookie(this, "rb", {pull, nullptr, seek, nullptr}));
        if (!f || setvbuf(f.get(), reinterpret_cast<char *>(buffer.data()), _IOFBF, buffer.size())) return {};
        return f;
    }

    llama_model_ptr load() {
        if (!merge()) return {};
        auto f = open();
        if (!f) return {};
        auto p = llama_model_default_params();
        p.n_gpu_layers = 0;
        p.use_extra_bufts = false;
        p.load_mode = LLAMA_LOAD_MODE_NONE;
        p.lazy_mode = LLAMA_LAZY_MODE_OFF;
        llama_model_ptr model(llama_model_load_from_file_ptr(f.get(), p));
        if (error || std::ferror(f.get())) return {};
        return model;
    }
};
}
}
