#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#if defined(__AVX2__) && defined(__FMA__)
#include <immintrin.h>
#endif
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

static inline uint32_t load_u32(const uint8_t *p) {
    uint32_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static inline void store_u32(uint8_t *p, uint32_t v) {
    memcpy(p, &v, sizeof(v));
}

static inline float bf16_to_f32_scalar(const uint8_t *p) {
    uint16_t h;
    uint32_t u;
    float f;
    memcpy(&h, p, sizeof(h));
    u = ((uint32_t)h) << 16;
    memcpy(&f, &u, sizeof(f));
    return f;
}

static inline float silu_f32(float z) {
    if (z >= 0.0f) {
        return z / (1.0f + expf(-z));
    }
    float ez = expf(z);
    return (z * ez) / (1.0f + ez);
}

#if defined(__AVX2__) && defined(__FMA__)
static inline __m256 loadu_f32x8(const uint8_t *p) {
    __m256 v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static inline __m256 load_bf16x8(const uint8_t *p) {
    __m128i h;
    memcpy(&h, p, sizeof(h));
    return _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_cvtepu16_epi32(h), 16));
}

static inline float hsum256_ps(__m256 v) {
    __m128 lo = _mm256_castps256_ps128(v);
    __m128 hi = _mm256_extractf128_ps(v, 1);
    __m128 sum = _mm_add_ps(lo, hi);
    __m128 shuf = _mm_movehdup_ps(sum);
    sum = _mm_add_ps(sum, shuf);
    shuf = _mm_movehl_ps(shuf, sum);
    sum = _mm_add_ss(sum, shuf);
    return _mm_cvtss_f32(sum);
}
#else
static inline float load_f32(const uint8_t *p) {
    float v;
    memcpy(&v, p, sizeof(v));
    return v;
}
#endif

static int check_range(size_t off, size_t len, size_t total) {
    return off <= total && len <= total - off;
}

static int validate_weight_bounds(size_t wn) {
    const size_t emb_bytes = VOCAB_SIZE * HIDDEN_SIZE * 2U;
    const size_t norm_bytes = HIDDEN_SIZE * 2U;
    const size_t qk_norm_bytes = HEAD_DIM * 2U;
    const size_t q_bytes = Q_DIM * HIDDEN_SIZE * 2U;
    const size_t kv_bytes = KV_DIM * HIDDEN_SIZE * 2U;
    const size_t o_bytes = HIDDEN_SIZE * Q_DIM * 2U;
    const size_t mlp_bytes = INTERMEDIATE_SIZE * HIDDEN_SIZE * 2U;

    if (!check_range(embedding, emb_bytes, wn) ||
        !check_range(final_norm, norm_bytes, wn) ||
        !check_range(output_head, emb_bytes, wn)) {
        return 0;
    }
    for (size_t l = 0U; l < NUM_LAYERS; ++l) {
        if (!check_range(pre_norm[l], norm_bytes, wn) ||
            !check_range(post_norm[l], norm_bytes, wn) ||
            !check_range(q_proj[l], q_bytes, wn) ||
            !check_range(k_proj[l], kv_bytes, wn) ||
            !check_range(v_proj[l], kv_bytes, wn) ||
            !check_range(o_proj[l], o_bytes, wn) ||
            !check_range(q_norm[l], qk_norm_bytes, wn) ||
            !check_range(k_norm[l], qk_norm_bytes, wn) ||
            !check_range(v_gate[l], mlp_bytes, wn) ||
            !check_range(v_up[l], mlp_bytes, wn) ||
            !check_range(v_down[l], mlp_bytes, wn)) {
            return 0;
        }
    }
    return 1;
}

static void load_bf16_row(float *out, const uint8_t *src, size_t n) {
    size_t i = 0U;
#if defined(__AVX2__) && defined(__FMA__)
    for (; i + 8U <= n; i += 8U) {
        _mm256_storeu_ps(out + i, load_bf16x8(src + i * 2U));
    }
#endif
    for (; i < n; ++i) {
        out[i] = bf16_to_f32_scalar(src + i * 2U);
    }
}

static void rmsnorm_bf16(float *out, const float *in, const uint8_t *w_bf16, size_t n) {
    float sum_sq = 0.0f;
    size_t i = 0U;
#if defined(__AVX2__) && defined(__FMA__)
    __m256 acc0 = _mm256_setzero_ps();
    __m256 acc1 = _mm256_setzero_ps();
    for (; i + 16U <= n; i += 16U) {
        __m256 v0 = _mm256_loadu_ps(in + i);
        __m256 v1 = _mm256_loadu_ps(in + i + 8U);
        acc0 = _mm256_fmadd_ps(v0, v0, acc0);
        acc1 = _mm256_fmadd_ps(v1, v1, acc1);
    }
    sum_sq = hsum256_ps(_mm256_add_ps(acc0, acc1));
#endif
    for (; i < n; ++i) {
        sum_sq += in[i] * in[i];
    }
    float inv_rms = 1.0f / sqrtf(sum_sq / (float)n + RMS_NORM_EPS);
    i = 0U;
#if defined(__AVX2__) && defined(__FMA__)
    __m256 scale_v = _mm256_set1_ps(inv_rms);
    for (; i + 8U <= n; i += 8U) {
        __m256 xv = _mm256_loadu_ps(in + i);
        __m256 wv = load_bf16x8(w_bf16 + i * 2U);
        _mm256_storeu_ps(out + i, _mm256_mul_ps(_mm256_mul_ps(xv, scale_v), wv));
    }
#endif
    for (; i < n; ++i) {
        out[i] = (in[i] * inv_rms) * bf16_to_f32_scalar(w_bf16 + i * 2U);
    }
}

static inline float dot1_bf16_f32(const uint8_t *w, const float *x, size_t in_dim) {
    float sum = 0.0f;
    size_t k = 0U;
#if defined(__AVX2__) && defined(__FMA__)
    __m256 acc0 = _mm256_setzero_ps();
    __m256 acc1 = _mm256_setzero_ps();
    for (; k + 16U <= in_dim; k += 16U) {
        size_t kb = k * 2U;
        __m256 xv0 = _mm256_loadu_ps(x + k);
        __m256 xv1 = _mm256_loadu_ps(x + k + 8U);
        acc0 = _mm256_fmadd_ps(load_bf16x8(w + kb), xv0, acc0);
        acc1 = _mm256_fmadd_ps(load_bf16x8(w + kb + 16U), xv1, acc1);
    }
    sum = hsum256_ps(_mm256_add_ps(acc0, acc1));
#endif
    for (; k < in_dim; ++k) {
        sum += bf16_to_f32_scalar(w + k * 2U) * x[k];
    }
    return sum;
}

static inline void dot4_bf16_f32(
    const uint8_t *w,
    size_t row_bytes,
    const float *x,
    size_t in_dim,
    float out4[4]
) {
    const uint8_t *r0 = w;
    const uint8_t *r1 = r0 + row_bytes;
    const uint8_t *r2 = r1 + row_bytes;
    const uint8_t *r3 = r2 + row_bytes;
    float s0 = 0.0f;
    float s1 = 0.0f;
    float s2 = 0.0f;
    float s3 = 0.0f;
    size_t k = 0U;
#if defined(__AVX2__) && defined(__FMA__)
    __m256 acc0a = _mm256_setzero_ps();
    __m256 acc0b = _mm256_setzero_ps();
    __m256 acc1a = _mm256_setzero_ps();
    __m256 acc1b = _mm256_setzero_ps();
    __m256 acc2a = _mm256_setzero_ps();
    __m256 acc2b = _mm256_setzero_ps();
    __m256 acc3a = _mm256_setzero_ps();
    __m256 acc3b = _mm256_setzero_ps();
    for (; k + 16U <= in_dim; k += 16U) {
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
    s0 = hsum256_ps(_mm256_add_ps(acc0a, acc0b));
    s1 = hsum256_ps(_mm256_add_ps(acc1a, acc1b));
    s2 = hsum256_ps(_mm256_add_ps(acc2a, acc2b));
    s3 = hsum256_ps(_mm256_add_ps(acc3a, acc3b));
#endif
    for (; k < in_dim; ++k) {
        size_t kb = k * 2U;
        float xv = x[k];
        s0 += bf16_to_f32_scalar(r0 + kb) * xv;
        s1 += bf16_to_f32_scalar(r1 + kb) * xv;
        s2 += bf16_to_f32_scalar(r2 + kb) * xv;
        s3 += bf16_to_f32_scalar(r3 + kb) * xv;
    }
    out4[0] = s0;
    out4[1] = s1;
    out4[2] = s2;
    out4[3] = s3;
}

static void matvec_bf16(
    float *out,
    const uint8_t *w,
    const float *x,
    size_t out_dim,
    size_t in_dim,
    int accumulate
) {
    const size_t row_bytes = in_dim * 2U;
    size_t r = 0U;
    for (; r + 4U <= out_dim; r += 4U) {
        float v4[4];
        dot4_bf16_f32(w + r * row_bytes, row_bytes, x, in_dim, v4);
        if (accumulate) {
            out[r] += v4[0];
            out[r + 1U] += v4[1];
            out[r + 2U] += v4[2];
            out[r + 3U] += v4[3];
        } else {
            out[r] = v4[0];
            out[r + 1U] = v4[1];
            out[r + 2U] = v4[2];
            out[r + 3U] = v4[3];
        }
    }
    for (; r < out_dim; ++r) {
        float val = dot1_bf16_f32(w + r * row_bytes, x, in_dim);
        if (accumulate) {
            out[r] += val;
        } else {
            out[r] = val;
        }
    }
}

static void mlp_gate_up_silu(
    float *mid,
    const uint8_t *w_gate,
    const uint8_t *w_up,
    const float *x,
    size_t out_dim,
    size_t in_dim
) {
    const size_t row_bytes = in_dim * 2U;
    size_t r = 0U;
    for (; r + 4U <= out_dim; r += 4U) {
        float g4[4];
        float u4[4];
        dot4_bf16_f32(w_gate + r * row_bytes, row_bytes, x, in_dim, g4);
        dot4_bf16_f32(w_up + r * row_bytes, row_bytes, x, in_dim, u4);
        mid[r] = silu_f32(g4[0]) * u4[0];
        mid[r + 1U] = silu_f32(g4[1]) * u4[1];
        mid[r + 2U] = silu_f32(g4[2]) * u4[2];
        mid[r + 3U] = silu_f32(g4[3]) * u4[3];
    }
    for (; r < out_dim; ++r) {
        float g = dot1_bf16_f32(w_gate + r * row_bytes, x, in_dim);
        float u = dot1_bf16_f32(w_up + r * row_bytes, x, in_dim);
        mid[r] = silu_f32(g) * u;
    }
}

static void apply_rope_heads(
    float *vecs,
    size_t num_heads,
    const float *cos_row,
    const float *sin_row
) {
    for (size_t h = 0U; h < num_heads; ++h) {
        float *head = vecs + h * HEAD_DIM;
        size_t j = 0U;
#if defined(__AVX2__) && defined(__FMA__)
        for (; j + 8U <= HALF_HEAD_DIM; j += 8U) {
            __m256 a = _mm256_loadu_ps(head + j);
            __m256 b = _mm256_loadu_ps(head + j + HALF_HEAD_DIM);
            __m256 c = _mm256_loadu_ps(cos_row + j);
            __m256 s = _mm256_loadu_ps(sin_row + j);
            __m256 na = _mm256_sub_ps(_mm256_mul_ps(a, c), _mm256_mul_ps(b, s));
            __m256 nb = _mm256_add_ps(_mm256_mul_ps(b, c), _mm256_mul_ps(a, s));
            _mm256_storeu_ps(head + j, na);
            _mm256_storeu_ps(head + j + HALF_HEAD_DIM, nb);
        }
#endif
        for (; j < HALF_HEAD_DIM; ++j) {
            float a = head[j];
            float b = head[j + HALF_HEAD_DIM];
            float c = cos_row[j];
            float s = sin_row[j];
            head[j] = a * c - b * s;
            head[j + HALF_HEAD_DIM] = b * c + a * s;
        }
    }
}

static inline void dot_f32_2x128(
    const float *q0,
    const float *q1,
    const uint8_t *kt,
    float *d0,
    float *d1
) {
#if defined(__AVX2__) && defined(__FMA__)
    __m256 acc0a = _mm256_setzero_ps();
    __m256 acc0b = _mm256_setzero_ps();
    __m256 acc1a = _mm256_setzero_ps();
    __m256 acc1b = _mm256_setzero_ps();
    for (size_t d = 0U; d < HEAD_DIM; d += 16U) {
        __m256 k0 = loadu_f32x8(kt + d * sizeof(float));
        __m256 k1 = loadu_f32x8(kt + (d + 8U) * sizeof(float));
        acc0a = _mm256_fmadd_ps(_mm256_loadu_ps(q0 + d), k0, acc0a);
        acc0b = _mm256_fmadd_ps(_mm256_loadu_ps(q0 + d + 8U), k1, acc0b);
        acc1a = _mm256_fmadd_ps(_mm256_loadu_ps(q1 + d), k0, acc1a);
        acc1b = _mm256_fmadd_ps(_mm256_loadu_ps(q1 + d + 8U), k1, acc1b);
    }
    *d0 = hsum256_ps(_mm256_add_ps(acc0a, acc0b));
    *d1 = hsum256_ps(_mm256_add_ps(acc1a, acc1b));
#else
    float s0 = 0.0f;
    float s1 = 0.0f;
    for (size_t d = 0U; d < HEAD_DIM; ++d) {
        float kv = load_f32(kt + d * sizeof(float));
        s0 += q0[d] * kv;
        s1 += q1[d] * kv;
    }
    *d0 = s0;
    *d1 = s1;
#endif
}

static inline void axpy_f32_2x128(
    float *out0,
    float *out1,
    const uint8_t *vt,
    float w0,
    float w1
) {
#if defined(__AVX2__) && defined(__FMA__)
    __m256 w0v = _mm256_set1_ps(w0);
    __m256 w1v = _mm256_set1_ps(w1);
    for (size_t d = 0U; d < HEAD_DIM; d += 8U) {
        __m256 vv = loadu_f32x8(vt + d * sizeof(float));
        __m256 o0 = _mm256_loadu_ps(out0 + d);
        __m256 o1 = _mm256_loadu_ps(out1 + d);
        _mm256_storeu_ps(out0 + d, _mm256_fmadd_ps(w0v, vv, o0));
        _mm256_storeu_ps(out1 + d, _mm256_fmadd_ps(w1v, vv, o1));
    }
#else
    for (size_t d = 0U; d < HEAD_DIM; ++d) {
        float vv = load_f32(vt + d * sizeof(float));
        out0[d] += w0 * vv;
        out1[d] += w1 * vv;
    }
#endif
}

static void gqa_attention_layer(
    float *attn_out,
    const float *q,
    const uint8_t *state,
    size_t layer,
    uint32_t pos,
    float scores0[MAX_SEQ_LEN],
    float scores1[MAX_SEQ_LEN]
) {
    const float scale = 1.0f / sqrtf((float)HEAD_DIM);
    for (size_t kv_h = 0U; kv_h < NUM_KV_HEADS; ++kv_h) {
        const float *q0 = q + (2U * kv_h) * HEAD_DIM;
        const float *q1 = q + (2U * kv_h + 1U) * HEAD_DIM;
        float *out0 = attn_out + (2U * kv_h) * HEAD_DIM;
        float *out1 = attn_out + (2U * kv_h + 1U) * HEAD_DIM;
        size_t head_base = (layer * NUM_KV_HEADS + kv_h) * MAX_SEQ_LEN * HEAD_DIM * sizeof(float);
        const uint8_t *k_base = state + STATE_K_OFF + head_base;
        const uint8_t *v_base = state + STATE_V_OFF + head_base;
        float max0 = 0.0f;
        float max1 = 0.0f;
        for (uint32_t t = 0U; t <= pos; ++t) {
            const uint8_t *kt = k_base + (size_t)t * HEAD_DIM * sizeof(float);
            float d0 = 0.0f;
            float d1 = 0.0f;
            dot_f32_2x128(q0, q1, kt, &d0, &d1);
            float s0 = d0 * scale;
            float s1 = d1 * scale;
            scores0[t] = s0;
            scores1[t] = s1;
            if (t == 0U || s0 > max0) {
                max0 = s0;
            }
            if (t == 0U || s1 > max1) {
                max1 = s1;
            }
        }
        float sum0 = 0.0f;
        float sum1 = 0.0f;
        for (uint32_t t = 0U; t <= pos; ++t) {
            float w0 = expf(scores0[t] - max0);
            float w1 = expf(scores1[t] - max1);
            scores0[t] = w0;
            scores1[t] = w1;
            sum0 += w0;
            sum1 += w1;
        }
        float inv_sum0 = 1.0f / sum0;
        float inv_sum1 = 1.0f / sum1;
        for (uint32_t t = 0U; t <= pos; ++t) {
            scores0[t] *= inv_sum0;
            scores1[t] *= inv_sum1;
        }
        for (size_t d = 0U; d < HEAD_DIM; ++d) {
            out0[d] = 0.0f;
            out1[d] = 0.0f;
        }
        for (uint32_t t = 0U; t <= pos; ++t) {
            const uint8_t *vt = v_base + (size_t)t * HEAD_DIM * sizeof(float);
            axpy_f32_2x128(out0, out1, vt, scores0[t], scores1[t]);
        }
    }
}

static uint32_t lm_head_argmax(
    const uint8_t *w_head,
    const float *x,
    size_t vocab,
    size_t in_dim
) {
    const size_t row_bytes = in_dim * 2U;
    uint32_t best_idx = 0U;
    float best_val = 0.0f;
    int have_best = 0;
    size_t r = 0U;
    for (; r + 4U <= vocab; r += 4U) {
        float vals[4];
        dot4_bf16_f32(w_head + r * row_bytes, row_bytes, x, in_dim, vals);
        for (size_t i = 0U; i < 4U; ++i) {
            float val = vals[i];
            if (!isfinite(val)) {
                return UINT32_MAX;
            }
            if (!have_best || val > best_val) {
                best_val = val;
                best_idx = (uint32_t)(r + i);
                have_best = 1;
            }
        }
    }
    for (; r < vocab; ++r) {
        float val = dot1_bf16_f32(w_head + r * row_bytes, x, in_dim);
        if (!isfinite(val)) {
            return UINT32_MAX;
        }
        if (!have_best || val > best_val) {
            best_val = val;
            best_idx = (uint32_t)r;
            have_best = 1;
        }
    }
    return have_best ? best_idx : UINT32_MAX;
}

uint32_t qwen_init(const uint8_t *weights, size_t wn, uint8_t *state, size_t sn) {
    if (weights == NULL || state == NULL) {
        return UINT32_MAX;
    }
    if (wn != WEIGHTS_BYTES || sn != STATE_BYTES) {
        return UINT32_MAX;
    }
    if (!validate_weight_bounds(wn)) {
        return UINT32_MAX;
    }
    memset(state, 0, STATE_HEADER_BYTES);
    double inv_freq[HALF_HEAD_DIM];
    for (size_t j = 0U; j < HALF_HEAD_DIM; ++j) {
        inv_freq[j] = 1.0 / pow(ROPE_THETA, (double)(2U * j) / (double)HEAD_DIM);
    }
    for (size_t p = 0U; p < MAX_SEQ_LEN; ++p) {
        float cos_buf[HALF_HEAD_DIM];
        float sin_buf[HALF_HEAD_DIM];
        double pd = (double)p;
        for (size_t j = 0U; j < HALF_HEAD_DIM; ++j) {
            double angle = pd * inv_freq[j];
            cos_buf[j] = (float)cos(angle);
            sin_buf[j] = (float)sin(angle);
        }
        size_t row_off = p * HALF_HEAD_DIM * sizeof(float);
        memcpy(state + STATE_ROPE_COS_OFF + row_off, cos_buf, sizeof(cos_buf));
        memcpy(state + STATE_ROPE_SIN_OFF + row_off, sin_buf, sizeof(sin_buf));
    }
    store_u32(state + STATE_MAGIC_OFF, STATE_MAGIC);
    store_u32(state + STATE_VALID_OFF, 0U);
    return 0U;
}

uint32_t qwen_step(
    const uint8_t *weights,
    size_t wn,
    uint8_t *state,
    size_t sn,
    uint32_t token,
    uint32_t pos,
    uint32_t logits
) {
    if (weights == NULL || state == NULL) {
        return UINT32_MAX;
    }
    if (wn != WEIGHTS_BYTES || sn != STATE_BYTES) {
        return UINT32_MAX;
    }
    if (token >= VOCAB_SIZE || pos >= MAX_SEQ_LEN || logits > 1U) {
        return UINT32_MAX;
    }
    if (!validate_weight_bounds(wn)) {
        return UINT32_MAX;
    }
    if (load_u32(state + STATE_MAGIC_OFF) != STATE_MAGIC) {
        return UINT32_MAX;
    }
    uint32_t valid_len = load_u32(state + STATE_VALID_OFF);
    if (valid_len > MAX_SEQ_LEN || pos > valid_len) {
        return UINT32_MAX;
    }

    _Alignas(32) float x[HIDDEN_SIZE];
    _Alignas(32) float x_norm[HIDDEN_SIZE];
    _Alignas(32) float q_buf[Q_DIM];
    _Alignas(32) float k_buf[KV_DIM];
    _Alignas(32) float v_buf[KV_DIM];
    _Alignas(32) float attn_out[Q_DIM];
    _Alignas(32) float mid[INTERMEDIATE_SIZE];
    _Alignas(32) float cos_row[HALF_HEAD_DIM];
    _Alignas(32) float sin_row[HALF_HEAD_DIM];
    _Alignas(32) float scores0[MAX_SEQ_LEN];
    _Alignas(32) float scores1[MAX_SEQ_LEN];

    size_t rope_row_off = (size_t)pos * HALF_HEAD_DIM * sizeof(float);
    memcpy(cos_row, state + STATE_ROPE_COS_OFF + rope_row_off, sizeof(cos_row));
    memcpy(sin_row, state + STATE_ROPE_SIN_OFF + rope_row_off, sizeof(sin_row));

    load_bf16_row(x, weights + embedding + (size_t)token * HIDDEN_SIZE * 2U, HIDDEN_SIZE);

    for (size_t l = 0U; l < NUM_LAYERS; ++l) {
        rmsnorm_bf16(x_norm, x, weights + pre_norm[l], HIDDEN_SIZE);

        matvec_bf16(q_buf, weights + q_proj[l], x_norm, Q_DIM, HIDDEN_SIZE, 0);
        matvec_bf16(k_buf, weights + k_proj[l], x_norm, KV_DIM, HIDDEN_SIZE, 0);
        matvec_bf16(v_buf, weights + v_proj[l], x_norm, KV_DIM, HIDDEN_SIZE, 0);

        for (size_t h = 0U; h < NUM_Q_HEADS; ++h) {
            rmsnorm_bf16(q_buf + h * HEAD_DIM, q_buf + h * HEAD_DIM, weights + q_norm[l], HEAD_DIM);
        }
        for (size_t h = 0U; h < NUM_KV_HEADS; ++h) {
            rmsnorm_bf16(k_buf + h * HEAD_DIM, k_buf + h * HEAD_DIM, weights + k_norm[l], HEAD_DIM);
        }

        apply_rope_heads(q_buf, NUM_Q_HEADS, cos_row, sin_row);
        apply_rope_heads(k_buf, NUM_KV_HEADS, cos_row, sin_row);

        for (size_t kv_h = 0U; kv_h < NUM_KV_HEADS; ++kv_h) {
            size_t slot_off = (((l * NUM_KV_HEADS + kv_h) * MAX_SEQ_LEN + (size_t)pos) * HEAD_DIM) * sizeof(float);
            memcpy(state + STATE_K_OFF + slot_off, k_buf + kv_h * HEAD_DIM, HEAD_DIM * sizeof(float));
            memcpy(state + STATE_V_OFF + slot_off, v_buf + kv_h * HEAD_DIM, HEAD_DIM * sizeof(float));
        }

        gqa_attention_layer(attn_out, q_buf, state, l, pos, scores0, scores1);
        matvec_bf16(x, weights + o_proj[l], attn_out, HIDDEN_SIZE, Q_DIM, 1);

        rmsnorm_bf16(x_norm, x, weights + post_norm[l], HIDDEN_SIZE);
        mlp_gate_up_silu(mid, weights + v_gate[l], weights + v_up[l], x_norm, INTERMEDIATE_SIZE, HIDDEN_SIZE);
        matvec_bf16(x, weights + v_down[l], mid, HIDDEN_SIZE, INTERMEDIATE_SIZE, 1);
    }

    if (logits == 0U) {
        for (size_t i = 0U; i < HIDDEN_SIZE; ++i) {
            if (!isfinite(x[i])) {
                return UINT32_MAX;
            }
        }
        store_u32(state + STATE_VALID_OFF, pos + 1U);
        return 0U;
    }

    rmsnorm_bf16(x_norm, x, weights + final_norm, HIDDEN_SIZE);
    uint32_t best = lm_head_argmax(weights + output_head, x_norm, VOCAB_SIZE, HIDDEN_SIZE);
    if (best == UINT32_MAX) {
        return UINT32_MAX;
    }
    store_u32(state + STATE_VALID_OFF, pos + 1U);
    return best;
}
