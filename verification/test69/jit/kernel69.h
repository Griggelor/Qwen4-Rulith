#ifndef Q4R_JIT_KERNEL69_H
#define Q4R_JIT_KERNEL69_H

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <vector>

// Request-local diagnostic. Independent scalar implementation of a compact
// kernel ridge predictor for raw scores on ONE immutable list of token ids.
// All rows must be true target transitions. The caller owns path validation,
// row alignment, and resetting this state at a context or shortlist change.
namespace q4rjit69 {
struct solver {
    static constexpr int limit = 32;
    static constexpr int warmup = 8;
    static constexpr int max_scores = 64;

    bool init(int h, int scores) {
        *this = solver{};
        if (h < 1 || h > 3072 || scores < 1 || scores > max_scores) return false;
        rows.resize(limit * (2*h + scores));
        inverse.resize(limit * limit);
        coef.resize(limit * scores);
        dim = h;
        width = scores;
        return true;
    }

    bool ready() const noexcept { return fitted; }
    int samples() const noexcept { return used; }

    bool predict(const float *parent, const float *emb, double *out) const noexcept {
        if (!fitted || !out || !valid(parent, dim) || !valid(emb, dim)) return false;
        double scores[max_scores] = {};
        const double n = norm(parent, emb);
        for (int i = 0; i < used; ++i) {
            const double k = kernel(i, parent, emb, n);
            for (int j = 0; j < width; ++j) scores[j] += coef[i*width+j] * k;
        }
        for (int j = 0; j < width; ++j) if (!finite(scores[j])) return false;
        std::memcpy(out, scores, sizeof(double)*width);
        return true;
    }

    bool add(const float *parent, const float *emb, const float *raw_scores, bool accepted) noexcept {
        if (!dim || !valid(parent, dim) || !valid(emb, dim) || !valid(raw_scores, width)) return false;
        int idx = used;
        if ((accepted && positives == limit/2) || used == limit) {
            const bool evict_positive = accepted && positives == limit/2;
            idx = -1;
            for (int i = 0; i < used; ++i) {
                if (positive[i] == evict_positive && (idx < 0 || age[i] < age[idx])) idx = i;
            }
            if (idx < 0 || !erase(idx)) return invalidate();
            positives -= int(positive[idx]);
        } else {
            ++used;
        }
        float *dst = rows.data() + idx*(2*dim + width);
        std::memcpy(dst, parent, sizeof(float)*dim);
        std::memcpy(dst + dim, emb, sizeof(float)*dim);
        std::memcpy(dst + 2*dim, raw_scores, sizeof(float)*width);
        age[idx] = ++clock;
        positive[idx] = accepted;
        positives += int(accepted);
        if (!fitted) {
            if (used < warmup) return true;
            if (!calibrate()) return invalidate();
            for (int i = 0; i < used; ++i) if (!extend(i, i+1)) return invalidate();
            fitted = true;
        } else if (!extend(idx, used)) {
            return invalidate();
        }
        return true;
    }

private:
    // Reuse storage after removing the oldest entry of the appropriate FIFO.
    int dim = 0, width = 0, used = 0, positives = 0;
    bool fitted = false;
    bool positive[limit] = {};
    std::uint64_t clock = 0, age[limit] = {};
    double beta2 = 0., sigma2 = 0., alpha = 0., norms[limit] = {};
    std::vector<float> rows;
    std::vector<double> inverse, coef;

    bool invalidate() noexcept {
        *this = solver{};
        return false;
    }
    static bool valid(const float *p, int n) noexcept {
        if (!p) return false;
        for (int i = 0; i < n; ++i) {
            std::uint32_t bits = 0;
            std::memcpy(&bits, p+i, sizeof(bits));
            if ((bits & 0x7f800000u) == 0x7f800000u) return false;
        }
        return true;
    }
    static bool finite(double value) noexcept {
        std::uint64_t bits = 0;
        std::memcpy(&bits, &value, sizeof(bits));
        return (bits & 0x7ff0000000000000ULL) != 0x7ff0000000000000ULL;
    }
    const float *row(int i) const noexcept {
        return rows.data() + i*(2*dim + width);
    }
    double dot(const float *x, const float *y) const noexcept {
        double s = 0.;
        for (int i = 0; i < dim; ++i) s += double(x[i])*double(y[i]);
        return s;
    }
    double norm(const float *h, const float *e) const noexcept {
        return dot(h,h) + beta2*dot(e,e);
    }
    double kernel(int i, const float *h, const float *e, double n) const noexcept {
        const float *x = row(i);
        const double d = dot(x,h) + beta2*dot(x+dim,e);
        const double dist2 = norms[i]+n-2.*d;
        return d + alpha*std::exp(-(dist2 > 0. ? dist2 : 0.)/(2.*sigma2));
    }

    // Scales are learned once from the first observed transitions. Unlike
    // prompt calibration this does not need the full embedding table or PP.
    bool calibrate() noexcept {
        double hh = 0., ee = 0.;
        for (int i = 0; i < warmup; ++i) {
            const float *x = row(i);
            hh += dot(x,x);
            ee += dot(x+dim,x+dim);
        }
        if (!(hh > 0. && ee > 0.)) return false;
        beta2 = hh / ee;
        alpha = (hh + beta2*ee) / warmup;
        for (int j = 0; j < 2*dim; ++j) {
            double mean = 0.;
            for (int i = 0; i < warmup; ++i) mean += row(i)[j];
            mean /= warmup;
            double v = 0.;
            for (int i = 0; i < warmup; ++i) {
                const double delta = row(i)[j] - mean;
                v += delta*delta;
            }
            sigma2 += j < dim ? v : beta2*v;
        }
        sigma2 /= warmup;
        return sigma2 > 0. && finite(sigma2) && finite(alpha) && finite(beta2);
    }

    // Remove one pair by a Schur complement. Its row and column become zero.
    bool erase(int r) noexcept {
        const double diag = inverse[r*limit+r];
        if (!(diag > 0.) || !finite(diag)) return false;
        for (int i = 0; i < used; ++i) if (i != r) {
            const double factor = inverse[i*limit+r]/diag;
            for (int j = 0; j < used; ++j) if (j != r)
                inverse[i*limit+j] -= factor * inverse[r*limit+j];
            for (int j = 0; j < width; ++j)
                coef[i*width+j] -= factor * coef[r*width+j];
        }
        for (int j = 0; j < used; ++j) inverse[r*limit+j] = inverse[j*limit+r] = 0.;
        for (int j = 0; j < width; ++j) coef[r*width+j] = 0.;
        return true;
    }

    // Insert at a free slot, using the rank-one inverse and coefficient update.
    bool extend(int r, int n) noexcept {
        constexpr double ridge = 100.;
        const float *x = row(r);
        norms[r] = norm(x, x+dim);
        double k[limit] = {}, u[limit] = {}, err[max_scores] = {};
        for (int j = 0; j < width; ++j) err[j] = x[2*dim+j];
        for (int i = 0; i < n; ++i) if (i != r) {
            k[i] = kernel(i, x, x+dim, norms[r]);
            for (int j = 0; j < width; ++j) err[j] -= k[i]*coef[i*width+j];
        }
        double pivot = norms[r] + alpha + ridge;
        for (int i = 0; i < n; ++i) if (i != r) {
            for (int j = 0; j < n; ++j) u[i] += inverse[i*limit+j]*k[j];
            pivot -= k[i]*u[i];
        }
        // In exact arithmetic a positive semidefinite kernel implies pivot >= ridge.
        if (!finite(pivot) || pivot < .5*ridge) return false;
        u[r] = -1.;
        for (int i = 0; i < n; ++i) {
            const double factor = u[i]/pivot;
            for (int j = 0; j <= i; ++j) {
                const double value = inverse[i*limit+j] + factor*u[j];
                if (!finite(value) || (i == j && !(value > 0.))) return false;
                inverse[i*limit+j] = inverse[j*limit+i] = value;
            }
            for (int j = 0; j < width; ++j) {
                coef[i*width+j] -= factor*err[j];
                if (!finite(coef[i*width+j])) return false;
            }
        }
        return true;
    }
};
}
#endif
