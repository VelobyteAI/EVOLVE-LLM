#include <immintrin.h>
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "offsets.h"

#define WEIGHTS_BYTES ((size_t)1503300328ULL)
#define STATE_BYTES ((size_t)64ULL * 1024ULL * 1024ULL)
#define VOCAB_SIZE ((size_t)151936U)
#define HIDDEN_SIZE ((size_t)1024U)
#define INTERMEDIATE_SIZE ((size_t)3072U)
#define NUM_LAYERS ((size_t)28U)
#define NUM_Q_HEADS ((size_t)16U)
#define NUM_KV_HEADS ((size_t)8U)
#define HEAD_DIM ((size_t)128U)
#define HALF_HEAD_DIM ((size_t)64U)
#define Q_DIM (NUM_Q_HEADS * HEAD_DIM)
#define KV_DIM (NUM_KV_HEADS * HEAD_DIM)
#define MAX_SEQ_LEN ((size_t)256U)
#define RMS_NORM_EPS 1.0e-6f
#define ROPE_THETA 1000000.0
#define STATE_MAGIC 0x51574E33U

#define STATE_MAGIC_OFF ((size_t)0U)
#define STATE_VALID_OFF ((size_t)4U)
#define STATE_HEADER_BYTES ((size_t)64U)
#define STATE_ROPE_COS_OFF STATE_HEADER_BYTES
#define STATE_ROPE_TABLE_BYTES (MAX_SEQ_LEN * HALF_HEAD_DIM * sizeof(float))
#define STATE_ROPE_SIN_OFF (STATE_ROPE_COS_OFF + STATE_ROPE_TABLE_BYTES)
#define STATE_K_OFF (STATE_ROPE_SIN_OFF + STATE_ROPE_TABLE_BYTES)
#define STATE_KV_BYTES (NUM_LAYERS * NUM_KV_HEADS * MAX_SEQ_LEN * HEAD_DIM * sizeof(float))
#define STATE_V_OFF (STATE_K_OFF + STATE_KV_BYTES)
#define STATE_USED_BYTES (STATE_V_OFF + STATE_KV_BYTES)

_Static_assert(STATE_USED_BYTES <= STATE_BYTES, "state layout exceeds 64 MiB");
_Static_assert((VOCAB_SIZE % 4U) == 0U && (HIDDEN_SIZE % 16U) == 0U && (INTERMEDIATE_SIZE % 16U) == 0U && (Q_DIM % 16U) == 0U, "dim alignment");

static inline uint32_t load_u32(const uint8_t *p) { uint32_t v; memcpy(&v, p, sizeof(v)); return v; }
static inline void store_u32(uint8_t *p, uint32_t v) { memcpy(p, &v, sizeof(v)); }

static inline float bf16_to_f32(const uint8_t *p) {
    uint16_t h;
    memcpy(&h, p, sizeof(h));
    uint32_t u = (uint32_t)h << 16;
    float f;
    memcpy(&f, &u, sizeof(f));
    return f;
}

static inline float silu_f32(float z) {
    if (z >= 0.0f) return z / (1.0f + expf(-z));
    float ez = expf(z);
    return (z * ez) / (1.0f + ez);
}

static inline __m256 load_bf16x8(const uint8_t *p) {
    __m128i h;
    memcpy(&h, p, sizeof(h));
    return _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_cvtepu16_epi32(h), 16));
}

static inline float hsum256_ps(__m256 v) {
    __m128 sum = _mm_add_ps(_mm256_castps256_ps128(v), _mm256_extractf128_ps(v, 1));
    __m128 shuf = _mm_movehdup_ps(sum);
    sum = _mm_add_ps(sum, shuf);
    shuf = _mm_movehl_ps(shuf, sum);
    return _mm_cvtss_f32(_mm_add_ss(sum, shuf));
}

static void rmsnorm_bf16(float *out, const float *in, const uint8_t *w_bf16, size_t n) {
    float sum_sq = 0.0f;
    for (size_t i = 0U; i < n; ++i) sum_sq += in[i] * in[i];
    float inv_rms = 1.0f / sqrtf(sum_sq / (float)n + RMS_NORM_EPS);
    for (size_t i = 0U; i < n; ++i) out[i] = (in[i] * inv_rms) * bf16_to_f32(w_bf16 + i * 2U);
}

static inline void dot4_bf16_f32(const uint8_t *w, size_t row_bytes, const float *x, size_t in_dim, float out4[4]) {
    const uint8_t *r0 = w, *r1 = r0 + row_bytes, *r2 = r1 + row_bytes, *r3 = r2 + row_bytes;
    __m256 acc0a = _mm256_setzero_ps(), acc0b = _mm256_setzero_ps();
    __m256 acc1a = _mm256_setzero_ps(), acc1b = _mm256_setzero_ps();
    __m256 acc2a = _mm256_setzero_ps(), acc2b = _mm256_setzero_ps();
    __m256 acc3a = _mm256_setzero_ps(), acc3b = _mm256_setzero_ps();
    for (size_t k = 0U; k < in_dim; k += 16U) {
        size_t kb = k * 2U;
        __m256 xv0 = _mm256_loadu_ps(x + k);
        __m256 xv1 = _mm256_loadu_ps(x + k + 8U);
        acc0a = _mm256_fmadd_ps(load_bf16x8(r0 + kb), xv0, acc0a);
        acc0b = _mm256_fmadd_ps(load_bf16x8(r0 + kb + 16U), xv1, acc0b);
        acc1a = _mm256_fmadd_ps(load_bf16x8(r1 + kb), xv0, acc1a);
        acc1b = _mm256_fmadd_ps(load_bf16x8(r1 + kb + 16U), xv1, acc1b);
        acc2a = _mm256_fmadd_ps(load_bf16x8(r2 + kb), xv0, acc2a);
        acc2b = _mm256_fmadd_ps(load_bf16x8(r2 + kb + 16U), xv1, acc2b);
        acc3a = _mm256_fmadd_ps(load_bf16x8(r3 + kb), xv0, acc3a);
        acc3b = _mm256_fmadd_ps(load_bf16x8(r3 + kb + 16U), xv1, acc3b);
    }
    out4[0] = hsum256_ps(_mm256_add_ps(acc0a, acc0b));
    out4[1] = hsum256_ps(_mm256_add_ps(acc1a, acc1b));
    out4[2] = hsum256_ps(_mm256_add_ps(acc2a, acc2b));
    out4[3] = hsum256_ps(_mm256_add_ps(acc3a, acc3b));
}

static void matvec_bf16(float *out, const uint8_t *w, const float *x, size_t out_dim, size_t in_dim, int accumulate) {
    const size_t row_bytes = in_dim * 2U;
    for (size_t r = 0U; r < out_dim; r += 4U) {
        float v4[4];
        dot4_bf16_f32(w + r * row_bytes, row_bytes, x, in_dim, v4);
        for (size_t i = 0U; i < 4U; ++i) out[r + i] = accumulate ? (out[r + i] + v4[i]) : v4[i];
    }
}

static void apply_rope_heads(float *vecs, size_t num_heads, const float *cos_row, const float *sin_row) {
    for (size_t h = 0U; h < num_heads; ++h) {
        float *head = vecs + h * HEAD_DIM;
        for (size_t j = 0U; j < HALF_HEAD_DIM; ++j) {
            float a = head[j], b = head[j + HALF_HEAD_DIM], c = cos_row[j], s = sin_row[j];
            head[j] = a * c - b * s;
            head[j + HALF_HEAD_DIM] = b * c + a * s;
        }
    }
}

static void gqa_attention_layer(float *attn_out, const float *q, const uint8_t *state, size_t layer, uint32_t pos) {
    const float scale = 1.0f / sqrtf((float)HEAD_DIM);
    float scores[MAX_SEQ_LEN], kv_row[HEAD_DIM];
    for (size_t qh = 0U; qh < NUM_Q_HEADS; ++qh) {
        const float *qh_vec = q + qh * HEAD_DIM;
        float *out_h = attn_out + qh * HEAD_DIM;
        size_t head_base = (layer * NUM_KV_HEADS + (qh >> 1U)) * MAX_SEQ_LEN * sizeof(kv_row);
        const uint8_t *k_base = state + STATE_K_OFF + head_base;
        const uint8_t *v_base = state + STATE_V_OFF + head_base;
        float max_s = 0.0f;
        for (uint32_t t = 0U; t <= pos; ++t) {
            memcpy(kv_row, k_base + (size_t)t * sizeof(kv_row), sizeof(kv_row));
            float dot = 0.0f;
            for (size_t d = 0U; d < HEAD_DIM; ++d) dot += qh_vec[d] * kv_row[d];
            scores[t] = dot * scale;
            if (t == 0U || scores[t] > max_s) max_s = scores[t];
        }
        float sum_w = 0.0f;
        for (uint32_t t = 0U; t <= pos; ++t) {
            scores[t] = expf(scores[t] - max_s);
            sum_w += scores[t];
        }
        float inv_sum = 1.0f / sum_w;
        memset(out_h, 0, sizeof(kv_row));
        for (uint32_t t = 0U; t <= pos; ++t) {
            float w = scores[t] * inv_sum;
            memcpy(kv_row, v_base + (size_t)t * sizeof(kv_row), sizeof(kv_row));
            for (size_t d = 0U; d < HEAD_DIM; ++d) out_h[d] += w * kv_row[d];
        }
    }
}

uint32_t llm_init(const uint8_t *weights, size_t wn, uint8_t *state, size_t sn) {
    if (weights == NULL || state == NULL || wn != WEIGHTS_BYTES || sn != STATE_BYTES) return UINT32_MAX;
    memset(state, 0, STATE_HEADER_BYTES);
    double inv_freq[HALF_HEAD_DIM];
    for (size_t j = 0U; j < HALF_HEAD_DIM; ++j) inv_freq[j] = 1.0 / pow(ROPE_THETA, (double)(2U * j) / (double)HEAD_DIM);
    for (size_t p = 0U; p < MAX_SEQ_LEN; ++p) {
        float cos_buf[HALF_HEAD_DIM], sin_buf[HALF_HEAD_DIM];
        for (size_t j = 0U; j < HALF_HEAD_DIM; ++j) {
            double angle = (double)p * inv_freq[j];
            cos_buf[j] = (float)cos(angle);
            sin_buf[j] = (float)sin(angle);
        }
        size_t row_off = p * sizeof(cos_buf);
        memcpy(state + STATE_ROPE_COS_OFF + row_off, cos_buf, sizeof(cos_buf));
        memcpy(state + STATE_ROPE_SIN_OFF + row_off, sin_buf, sizeof(sin_buf));
    }
    store_u32(state + STATE_MAGIC_OFF, STATE_MAGIC);
    store_u32(state + STATE_VALID_OFF, 0U);
    return 0U;
}

uint32_t llm_step(const uint8_t *weights, size_t wn, uint8_t *state, size_t sn, uint32_t token, uint32_t pos, uint32_t logits) {
    if (weights == NULL || state == NULL || wn != WEIGHTS_BYTES || sn != STATE_BYTES ||
        token >= VOCAB_SIZE || pos >= MAX_SEQ_LEN || logits > 1U ||
        load_u32(state + STATE_MAGIC_OFF) != STATE_MAGIC) {
        return UINT32_MAX;
    }
    uint32_t valid_len = load_u32(state + STATE_VALID_OFF);
    if (valid_len > MAX_SEQ_LEN || (pos != 0U && pos != valid_len)) return UINT32_MAX;
    if (pos == 0U) store_u32(state + STATE_VALID_OFF, 0U);
    _Alignas(32) float x[HIDDEN_SIZE], x_norm[HIDDEN_SIZE], q_buf[Q_DIM], k_buf[KV_DIM], v_buf[KV_DIM], attn_out[Q_DIM], mid[INTERMEDIATE_SIZE];
    float cos_row[HALF_HEAD_DIM], sin_row[HALF_HEAD_DIM];
    size_t rope_row_off = (size_t)pos * sizeof(cos_row);
    memcpy(cos_row, state + STATE_ROPE_COS_OFF + rope_row_off, sizeof(cos_row));
    memcpy(sin_row, state + STATE_ROPE_SIN_OFF + rope_row_off, sizeof(sin_row));
    const uint8_t *emb_row = weights + embedding + (size_t)token * HIDDEN_SIZE * 2U;
    for (size_t i = 0U; i < HIDDEN_SIZE; ++i) x[i] = bf16_to_f32(emb_row + i * 2U);
    for (size_t l = 0U; l < NUM_LAYERS; ++l) {
        rmsnorm_bf16(x_norm, x, weights + pre_norm[l], HIDDEN_SIZE);
        matvec_bf16(q_buf, weights + q_proj[l], x_norm, Q_DIM, HIDDEN_SIZE, 0);
        matvec_bf16(k_buf, weights + k_proj[l], x_norm, KV_DIM, HIDDEN_SIZE, 0);
        matvec_bf16(v_buf, weights + v_proj[l], x_norm, KV_DIM, HIDDEN_SIZE, 0);
        for (size_t h = 0U; h < NUM_Q_HEADS; ++h) rmsnorm_bf16(q_buf + h * HEAD_DIM, q_buf + h * HEAD_DIM, weights + q_norm[l], HEAD_DIM);
        for (size_t h = 0U; h < NUM_KV_HEADS; ++h) rmsnorm_bf16(k_buf + h * HEAD_DIM, k_buf + h * HEAD_DIM, weights + k_norm[l], HEAD_DIM);
        apply_rope_heads(q_buf, NUM_Q_HEADS, cos_row, sin_row);
        apply_rope_heads(k_buf, NUM_KV_HEADS, cos_row, sin_row);
        for (size_t kv_h = 0U; kv_h < NUM_KV_HEADS; ++kv_h) {
            size_t slot_off = ((l * NUM_KV_HEADS + kv_h) * MAX_SEQ_LEN + (size_t)pos) * HEAD_DIM * sizeof(float);
            memcpy(state + STATE_K_OFF + slot_off, k_buf + kv_h * HEAD_DIM, HEAD_DIM * sizeof(float));
            memcpy(state + STATE_V_OFF + slot_off, v_buf + kv_h * HEAD_DIM, HEAD_DIM * sizeof(float));
        }
        gqa_attention_layer(attn_out, q_buf, state, l, pos);
        matvec_bf16(x, weights + o_proj[l], attn_out, HIDDEN_SIZE, Q_DIM, 1);
        rmsnorm_bf16(x_norm, x, weights + post_norm[l], HIDDEN_SIZE);
        for (size_t r = 0U; r < INTERMEDIATE_SIZE; r += 4U) {
            float g4[4], u4[4];
            dot4_bf16_f32(weights + v_gate[l] + r * HIDDEN_SIZE * 2U, HIDDEN_SIZE * 2U, x_norm, HIDDEN_SIZE, g4);
            dot4_bf16_f32(weights + v_up[l] + r * HIDDEN_SIZE * 2U, HIDDEN_SIZE * 2U, x_norm, HIDDEN_SIZE, u4);
            for (size_t i = 0U; i < 4U; ++i) mid[r + i] = silu_f32(g4[i]) * u4[i];
        }
        matvec_bf16(x, weights + v_down[l], mid, HIDDEN_SIZE, INTERMEDIATE_SIZE, 1);
    }
    if (logits == 0U) {
        for (size_t i = 0U; i < HIDDEN_SIZE; ++i) if (!isfinite(x[i])) return UINT32_MAX;
        store_u32(state + STATE_VALID_OFF, pos + 1U);
        return 0U;
    }
    rmsnorm_bf16(x_norm, x, weights + final_norm, HIDDEN_SIZE);
    uint32_t best_idx = 0U;
    float best_val = 0.0f;
    int have_best = 0;
    for (size_t r = 0U; r < VOCAB_SIZE; r += 4U) {
        float vals[4];
        dot4_bf16_f32(weights + output_head + r * HIDDEN_SIZE * 2U, HIDDEN_SIZE * 2U, x_norm, HIDDEN_SIZE, vals);
        for (size_t i = 0U; i < 4U; ++i) {
            if (!isfinite(vals[i])) return UINT32_MAX;
            if (!have_best || vals[i] > best_val) {
                best_val = vals[i];
                best_idx = (uint32_t)(r + i);
                have_best = 1;
            }
        }
    }
    store_u32(state + STATE_VALID_OFF, pos + 1U);
    return best_idx;
}

uint32_t llm_retire(uint8_t *state, size_t sn) {
    if (state == NULL || sn != STATE_BYTES || load_u32(state + STATE_MAGIC_OFF) != STATE_MAGIC) return UINT32_MAX;
    store_u32(state + STATE_MAGIC_OFF, 0U);
    return 0U;
}
