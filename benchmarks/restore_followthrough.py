"""Bounded line-order observations around checkpoint markers, not request attribution."""
from collections import Counter

class RestoreFollowthrough:
    def __init__(self):
        self.launch=0
        self.counts=Counter()
        self.latest=None
    def new_launch(self,ordinal):
        self.launch=ordinal
        self.latest=None
    def checkpoint(self,kind):
        # Disk read is not a restore; a full reprocess is not a restore.
        if kind in ("checkpoint_restore_timing_observed","checkpoint_restore_trace_observed"):
            self.counts["restore_anchor_markers"]+=1
            if not self.launch:self.counts["unanchored_restore_markers"]+=1
            self.latest=dict(kind=kind,launch_ordinal=self.launch or None,
                progress_markers_after=0,final_markers_after=0,positive_generation_markers_after=0,
                drafted_positive_markers_after=0,full_reprocess_markers_after=0,
                ranked_markers_after=0,fault_signatures_after=0,qsa_capacity_assertions_after=0)
        elif kind=="checkpoint_full_reprocess_observed" and self.latest is not None:
            self.latest["full_reprocess_markers_after"]+=1
            self.counts["full_reprocess_markers_after_restore_anchor"]+=1
    def ranked(self):
        if self.latest is not None:
            self.latest["ranked_markers_after"]+=1
            self.counts["ranked_markers_after_restore_anchor"]+=1
        else:self.counts["ranked_markers_without_preceding_restore_anchor"]+=1
    def fault(self,kind):
        if self.latest is None:return
        self.latest["fault_signatures_after"]+=1
        self.counts["fault_signatures_after_restore_anchor"]+=1
        if kind=="qsa_block_capacity_assertion_signature":
            self.latest["qsa_capacity_assertions_after"]+=1
            self.counts["qsa_capacity_assertions_after_restore_anchor"]+=1
    def runtime(self,key,row):
        if self.latest is None:return
        self.latest["progress_markers_after" if key=="runtime.progress" else "final_markers_after"]+=1
        self.counts["generation_markers_after_restore_anchor"]+=1
        # A final event may report only work done before this log anchor.
        # These are positive counters, not a proof of new tokens.
        if row["gen"]>0:
            self.latest["positive_generation_markers_after"]+=1
            self.counts["positive_generation_markers_after_restore_anchor"]+=1
        if row["drafted"]>0:
            self.latest["drafted_positive_markers_after"]+=1
            self.counts["drafted_positive_markers_after_restore_anchor"]+=1
    def summary(self):
        c=self.counts
        if not c["restore_anchor_markers"]:state="NO_RESTORE_ANCHOR_OBSERVED"
        elif not self.launch or c["unanchored_restore_markers"] or self.launch!=1:
            state="PROCESS_BOUNDARY_REVIEW_REQUIRED"
        elif c["qsa_capacity_assertions_after_restore_anchor"]:state="QSA_ASSERTION_AFTER_RESTORE_MARKER"
        elif c["fault_signatures_after_restore_anchor"]:state="FAULT_SIGNATURE_AFTER_RESTORE_MARKER"
        elif self.latest["full_reprocess_markers_after"]:state="FULL_REPROCESS_AFTER_LATEST_RESTORE_MARKER"
        elif self.latest["positive_generation_markers_after"]:state="GENERATION_MARKER_AFTER_LATEST_RESTORE"
        else:state="NO_POSITIVE_GENERATION_MARKER_AFTER_LATEST_RESTORE"
        return dict(schema=1,state=state,marker_counts=dict(sorted(c.items())),
            latest_anchor=dict(self.latest) if self.latest is not None else None,
            same_request="NOT_ESTABLISHED",restore_correctness="NOT_ESTABLISHED",
            limitations=["Line ordering within supplied launch-marker boundaries only.",
                         "Timing and trace markers can describe the same restore; never count them as separate restores.",
                         "Ranked marker may precede the outer server restore marker; absence after an anchor is not a failed restore.",
                         "Generation counters may include work before the anchor; no request IDs, token parity or uninterrupted process proof.",
                         "Fault signatures are heuristic; private review and original checkpoint reproduction still required."])
