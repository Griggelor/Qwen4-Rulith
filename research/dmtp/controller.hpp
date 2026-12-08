#pragma once
// Greedy-only policy; exact namespace also embedded in the experimental server patch.
// Target verification/rollback and drafter lifecycle remain engine responsibilities.
#include <array>
#include <cstdint>
#include <stdexcept>
#include <algorithm>
#include <cmath>

namespace q4r_dmtp {
enum class Owner { ar, mtp, dflash2 };
struct Arm {
    Owner owner;
    int width;
};
struct Limits {
    bool mtp_ready;       // committed prefix synchronized, not merely loaded
    bool dflash_ready;
    int mtp_cap;          // model / user / runtime capacity
    int dflash_cap;
    int remaining;        // target output/context budget, including bonus token
};
struct Ticket {
    uint64_t epoch;
    uint64_t serial;
    Arm arm;
};
struct Observation {
    int proposed, accepted, emitted;
    uint64_t whole_cycle_us; // includes both context maintenance and target verification
    bool target_committed;
    bool rollback_complete;
};
struct Stats {
    double us = 0, tokens = 0;
    unsigned n = 0;
    uint64_t last = 0;
};

class Controller {
    static constexpr int N = 15; // AR + seven widths for each proposer
    static constexpr unsigned MIN_SAMPLES = 3, WINDOW = 24;
    static constexpr uint64_t PROBE_AGE = 128;
    std::array<Stats,N> stats_{};
    uint64_t epoch_ = 0, serial_ = 0, step_ = 0;
    uint64_t task_ = 0;
    int band_ = -1, current_ = -1, pending_ = -1;
    bool initialized_ = false;
    static int band(uint32_t n) {
        return n < 16384 ? 0 : n < 65536 ? 1 : n < 131072 ? 2 : n < 200000 ? 3 : 4;
    }
    static Arm arm(int i) {
        return i == 0 ? Arm{Owner::ar,0} : i <= 7 ? Arm{Owner::mtp,i} : Arm{Owner::dflash2,i-7};
    }
    static bool eligible(int i, const Limits & lim) {
        if (i == 0) return lim.remaining > 0;
        const auto a = arm(i);
        return a.width < lim.remaining && (a.owner == Owner::mtp ?
                lim.mtp_ready && a.width <= lim.mtp_cap :
                lim.dflash_ready && a.width <= lim.dflash_cap);
    }
    double rate(int i) const {
        const auto & s = stats_[i];
        return s.n >= MIN_SAMPLES && s.us > 0 ? s.tokens/s.us : 0;
    }
    void require_ticket(const Ticket & t) const {
        if (pending_ < 0 || t.epoch != epoch_ || t.serial != serial_ ||
                t.arm.owner != arm(pending_).owner || t.arm.width != arm(pending_).width)
            throw std::logic_error("stale or foreign proposal ticket");
    }
public:
    void begin(uint64_t task, uint32_t occupied, bool greedy) {
        if (!greedy) throw std::invalid_argument("DMTP prototype is greedy only");
        if (pending_ >= 0) throw std::logic_error("uncommitted cycle");
        if (!initialized_ || task_ != task || band_ != band(occupied)) {
            stats_ = {};
            current_ = -1;
            step_ = 0;
            task_ = task;
            band_ = band(occupied);
            ++epoch_;
            initialized_ = true;
        }
    }
    Ticket choose(const Limits & lim) {
        if (!initialized_ || pending_ >= 0) throw std::logic_error("invalid cycle lifecycle");
        if (lim.remaining <= 0 || lim.mtp_cap < 0 || lim.mtp_cap > 7 ||
                lim.dflash_cap < 0 || lim.dflash_cap > 7)
            throw std::invalid_argument("invalid capacity");
        int selected = -1;
        // First calibrate all currently legal arms, including AR. Never
        // measure a stale context. Then occasionally refresh stale samples.
        for (int i=0;i<N;++i)
            if (eligible(i,lim) && stats_[i].n < MIN_SAMPLES) { selected=i; break; }
        if (selected < 0) {
            uint64_t oldest = PROBE_AGE;
            for (int i=0;i<N;++i)
                if (eligible(i,lim) && i != current_ && step_-stats_[i].last > oldest) {
                    selected=i; oldest=step_-stats_[i].last;
                }
        }
        if (selected < 0) {
            selected = current_ >= 0 && eligible(current_,lim) ? current_ : 0;
            int best=selected;
            for (int i=0;i<N;++i)
                if (eligible(i,lim) && rate(i)>rate(best)) best=i;
            if (rate(best)>1.03*rate(selected)) selected=best;
        }
        pending_=selected;
        return Ticket{epoch_,++serial_,arm(selected)};
    }
    void observe(const Ticket & t, const Observation & o) {
        require_ticket(t);
        if (!o.target_committed || !o.rollback_complete || o.whole_cycle_us == 0 ||
                o.proposed < 0 || o.proposed > t.arm.width || o.accepted < 0 ||
                o.accepted > o.proposed || o.emitted < 1 || o.emitted > o.accepted+1)
            throw std::invalid_argument("incomplete or inconsistent target cycle");
        auto & s=stats_[pending_];
        s.n=std::min(s.n+1,WINDOW);
        s.us += (static_cast<double>(o.whole_cycle_us)-s.us)/s.n;
        s.tokens += (static_cast<double>(o.emitted)-s.tokens)/s.n;
        s.last=++step_;
        current_=pending_;
        pending_=-1;
    }
    // A caller must first complete recovery; do not record failure as throughput.
    void abort(const Ticket & t, bool recovered) {
        require_ticket(t);
        if (!recovered) throw std::logic_error("unrecovered context; stop generation");
        pending_=-1;
    }
};
}
