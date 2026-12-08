#pragma once
// Transaction contract for two independent neural draft contexts.
// This is a standalone integration component, not yet linked to llama-server.
#include "controller.hpp"
#include <cstdint>
#include <memory>
#include <stdexcept>
#include <utility>

namespace q4r_dmtp {
// Opaque target-owned prefix revision plus absolute next position. A cache
// restore or context shift must assign a new revision even at the same length.
struct Prefix {
    uint64_t revision;
    int64_t next_pos;
    bool operator==(const Prefix & p) const {
        return revision == p.revision && next_pos == p.next_pos;
    }
    bool operator!=(const Prefix & p) const { return !(*this == p); }
};
struct Checkpoint {
    virtual ~Checkpoint() = default;
};
// The real adapter must retain the actual target feature rows and correct
// token/position mapping. Prefix metadata alone is NOT enough to rebuild KV.
struct VerifiedUpdate {
    virtual ~VerifiedUpdate() = default;
    Prefix before, after;
    int proposed, accepted, emitted;
    VerifiedUpdate(Prefix b, Prefix a, int p, int ac, int e)
        : before(b), after(a), proposed(p), accepted(ac), emitted(e) {}
};
class DraftState {
public:
    virtual ~DraftState() = default;
    virtual const void * identity() const noexcept = 0;
    virtual Prefix prefix() const noexcept = 0;
    virtual std::unique_ptr<Checkpoint> checkpoint(Prefix) = 0;
    virtual bool restore(const Checkpoint &) noexcept = 0;
    // Remove all speculative suffix state, then catch up from authoritative
    // target features; retain exactly the accepted target prefix.
    virtual bool reconcile(const Checkpoint &, const VerifiedUpdate &) noexcept = 0;
};

class DualState {
    DraftState & mtp_;
    DraftState & dflash_;
    Prefix committed_{0,0};
    std::unique_ptr<Checkpoint> mtp_ck_, df_ck_;
    bool bound_=false, active_=false, poisoned_=false;
    uint64_t serial_=0;
    Arm selected_{Owner::ar,0};

    bool aligned(Prefix p) const noexcept {
        return mtp_.prefix()==p && dflash_.prefix()==p;
    }
    bool distinct() const noexcept {
        return mtp_.identity() && dflash_.identity() && mtp_.identity()!=dflash_.identity();
    }
    void close() noexcept {
        active_=false; mtp_ck_.reset(); df_ck_.reset();
    }
    bool restore_both() noexcept {
        const bool m=mtp_ck_ && mtp_.restore(*mtp_ck_);
        const bool d=df_ck_ && dflash_.restore(*df_ck_);
        return m && d && aligned(committed_);
    }
public:
    explicit DualState(DraftState & m,DraftState & d):mtp_(m),dflash_(d) {
        if (!distinct()) throw std::invalid_argument("aliased draft context");
    }
    ~DualState() {
        // Caller must still stop generation if the target already committed.
        // Never silently leave an uncommitted proposal in a draft context.
        if (active_) restore_both();
    }
    DualState(const DualState &)=delete;
    DualState & operator=(const DualState &)=delete;

    void bind(Prefix p) {
        if (active_ || !distinct() || p.next_pos<0 || p.revision==0 || !aligned(p))
            throw std::logic_error("both contexts must be rebuilt/restored to authoritative prefix");
        committed_=p; bound_=true; poisoned_=false;
    }
    bool ready() const noexcept {
        return bound_ && !active_ && !poisoned_ && distinct() && aligned(committed_);
    }
    struct Cycle { uint64_t serial; Prefix prefix; Arm arm; };
    Cycle begin(Arm a) {
        if (!ready()) throw std::logic_error("draft states not synchronized");
        if ((a.owner==Owner::ar && a.width!=0) ||
                ((a.owner==Owner::mtp || a.owner==Owner::dflash2) && (a.width<1 || a.width>7)) ||
                (a.owner!=Owner::ar && a.owner!=Owner::mtp && a.owner!=Owner::dflash2))
            throw std::invalid_argument("invalid proposal owner or width");
        auto m=mtp_.checkpoint(committed_);
        auto d=dflash_.checkpoint(committed_);
        if (!m || !d || !aligned(committed_)) {
            poisoned_=true;
            throw std::runtime_error("draft checkpoint failed");
        }
        mtp_ck_=std::move(m); df_ck_=std::move(d);
        selected_=a; active_=true;
        return {++serial_,committed_,a};
    }
    // A ticket cannot be reused after commit/abort or across a prefix rebind.
    bool valid(const Cycle & c) const noexcept {
        return active_ && c.serial==serial_ && c.prefix==committed_ &&
                c.arm.owner==selected_.owner && c.arm.width==selected_.width;
    }
    bool commit(const Cycle & c,const VerifiedUpdate & u) {
        if (!valid(c)) throw std::logic_error("stale transaction ticket");
        if (u.before!=committed_ || u.after.revision<=u.before.revision ||
                u.after.next_pos<u.before.next_pos || u.proposed<0 ||
                u.proposed>selected_.width || u.accepted<0 || u.accepted>u.proposed ||
                u.emitted<1 || u.emitted>u.accepted+1 ||
                u.after.next_pos-u.before.next_pos>u.proposed+1) {
            poisoned_=true;
            restore_both(); close();
            throw std::invalid_argument("invalid authoritative verification result");
        }
        // Do NOT infer the committed token span from emitted count: the
        // target's pending anchor / bonus token and EOG can differ.
        // Reconcile both even when only one proposed, to keep the loser ready.
        const bool m=mtp_.reconcile(*mtp_ck_,u);
        const bool d=dflash_.reconcile(*df_ck_,u);
        if (!m || !d || !aligned(u.after)) {
            restore_both(); close(); poisoned_=true;
            // Target may already have advanced: old draft checkpoints do not
            // make the pair ready. Require explicit rebuild/rebind.
            return false;
        }
        committed_=u.after; close();
        return true;
    }
    bool abort(const Cycle & c,Prefix authoritative) {
        if (!valid(c)) throw std::logic_error("stale transaction ticket");
        const bool restored=restore_both();
        close();
        poisoned_=!restored || authoritative!=committed_;
        return !poisoned_;
    }
};
}
