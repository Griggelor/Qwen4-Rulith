"""Conservative, bounded fault observations from private native logs.

Never return original lines, path fragments, exception messages or request IDs.
Heuristic external error signatures are not proof of cause or even process identity.
"""
import collections
import re
from restore_followthrough import RestoreFollowthrough

PATHFIX=re.compile(r"Q4R_ROCBLAS_PATH schema=([12]) local=1 replaced=([01])$")
PATH_ERROR=re.compile(r"Q4R_ROCBLAS_PATH error=[^\r\n]+$")
ENGINE_ERROR=re.compile(r"Q4R_ROCBLAS_PATH engine_load_error=([0-9]{1,10})$")
# Exact numeric exception spelling used by Windows. No stack text is retained.
ACCESS=re.compile(r"\b(?:0x)?c0000005\b",re.I)
ROCBLAS=re.compile(r"\brocblas\.dll\b",re.I)
TENSILE=re.compile(r"\bLoadLibraryFilePreload\b")
GPU_ERROR=re.compile(r"(?:^|[\s:])(?:HIP|CUDA) error(?:\s*:|\s*$)",re.I)
MODEL_ERROR=re.compile(r"(?:^|\s)failed to load models on startup:",re.I)
MODEL_LOADED=re.compile(r"(?:^|\s)model loaded\s*$")
LISTENING=re.compile(r"(?:^|\s)listening on (?:http[s]?://)?(?:127\.0\.0\.1|localhost|\[::1\]|0\.0\.0\.0|\[::\]):[0-9]{1,5}\s*$")
OOM=re.compile(r"\b(?:out of memory|hipErrorOutOfMemory|cudaErrorMemoryAllocation)\b",re.I)

QSA_BLOCK_ASSERT=re.compile(r"\bGGML_ASSERT\(\s*n_bid\s*<=\s*n_blocks\s*\)\s+failed\b")
CHECKPOINT_TIMING=re.compile(r"\bcheckpoint at ([0-9]{1,9}) restored in ([0-9]{1,10}\.[0-9]) ms$")
CHECKPOINT_DISK=re.compile(r"\bread checkpoint at ([0-9]{1,9}) tokens back from the disk tier in ([0-9]{1,10}) ms$")
CHECKPOINT_RESTORED=re.compile(r"\brestored context checkpoint \(pos_min = (-?[0-9]{1,9}), pos_max = (-?[0-9]{1,9}), n_tokens = ([0-9]{1,9}), n_past = ([0-9]{1,9}), size = ([0-9]{1,10}\.[0-9]{3}) MiB\)$")
CHECKPOINT_FULL_REPROCESS=re.compile(r"\bforcing full prompt re-processing due to lack of cache data \(likely due to SWA or hybrid/recurrent memory, see [^\r\n]+\)$")
CHECKPOINT_SLOT_FAILED=re.compile(r"\bfailed to load context checkpoint restored from a slot file$")
CHECKPOINT_ABORT=re.compile(r"\bfailed to restore context checkpoint\b")

class LogTriage:
    def __init__(self):
        self.counts=collections.Counter()
        self.recent=collections.deque(maxlen=16)
        self.checkpoint_counts=collections.Counter()
        self.checkpoints=collections.deque(maxlen=32)
        self.last_context=None
        self.last_generation=None
        self.stage="unknown"
        self.launches=0
        self.last_pathfix=None
        self.last_engine_error=None
        self.last_exception_line=None
        self.last_rocblas_line=None
        self.last_tensile_line=None
        self.lines=0
        self.followthrough=RestoreFollowthrough()

    def emit(self,kind,**extra):
        self.counts[kind]+=1
        self.followthrough.fault(kind)
        self.recent.append(dict(kind=kind,stage=self.stage,launch_ordinal=self.launches or None,
                                last_observed_context=self.last_context,
                                last_observed_generated=self.last_generation,**extra))

    def observe_checkpoint(self,kind,**extra):
        self.checkpoint_counts[kind]+=1
        self.followthrough.checkpoint(kind)
        self.checkpoints.append(dict(kind=kind,launch_ordinal=self.launches or None,
                                     last_observed_context=self.last_context,**extra))

    def observe_line(self,line):
        self.lines+=1
        i=line.find("Q4R_ROCBLAS_PATH")
        if i>=0:
            marker=line[i:].strip()
            m=PATHFIX.fullmatch(marker)
            if m:
                self.launches+=1
                self.followthrough.new_launch(self.launches)
                self.stage="launcher"
                self.last_context=self.last_generation=None
                self.last_exception_line=self.last_rocblas_line=self.last_tensile_line=None
                self.last_pathfix=dict(schema=int(m[1]),local=1,replaced=int(m[2]))
                self.counts["pathfix_local"]+=1
                return
            m=ENGINE_ERROR.fullmatch(marker)
            if m and int(m[1])<=0xffffffff:
                self.last_engine_error=int(m[1])
                self.emit("pathfix_engine_load_error",win32_code=int(m[1]))
                return
            if PATH_ERROR.fullmatch(marker):
                self.emit("pathfix_preflight_error")
                return
            self.counts["pathfix_unparsed"]+=1
        if MODEL_ERROR.search(line):
            self.emit("model_load_error_signature")
        elif MODEL_LOADED.search(line):
            self.stage="model_loaded"
            self.counts["model_loaded_signature"]+=1
        elif LISTENING.search(line):
            self.stage="listening"
            self.counts["listening_signature"]+=1
        # Exact known upstream signatures; no raw path, URL, slot/task ID or text.
        if QSA_BLOCK_ASSERT.search(line):
            self.emit("qsa_block_capacity_assertion_signature")
        if CHECKPOINT_ABORT.search(line):
            self.emit("checkpoint_restore_abort_signature")
        if CHECKPOINT_SLOT_FAILED.search(line):
            self.emit("checkpoint_slot_restore_failed_signature")
        if CHECKPOINT_FULL_REPROCESS.search(line):
            self.observe_checkpoint("checkpoint_full_reprocess_observed")
        m=CHECKPOINT_TIMING.search(line.strip())
        if m:
            self.observe_checkpoint("checkpoint_restore_timing_observed",tokens=int(m[1]),duration_ms=float(m[2]))
        m=CHECKPOINT_DISK.search(line.strip())
        if m:
            self.observe_checkpoint("checkpoint_disk_read_observed",tokens=int(m[1]),duration_ms=int(m[2]))
        m=CHECKPOINT_RESTORED.search(line.strip())
        if m:
            lo,hi,n,past=map(int,m.groups()[:4])
            if lo<=hi and past<=n:
                self.observe_checkpoint("checkpoint_restore_trace_observed",pos_min=lo,pos_max=hi,tokens=n,n_past=past,size_mib=float(m[5]))
            else:
                self.emit("checkpoint_restore_trace_invalid")
        if GPU_ERROR.search(line):
            self.emit("gpu_api_error_signature")
        if OOM.search(line):
            self.emit("out_of_memory_signature")
        if ACCESS.search(line):
            self.last_exception_line=self.lines
            self.emit("windows_access_violation_signature")
        if ROCBLAS.search(line):
            self.last_rocblas_line=self.lines
        if TENSILE.search(line):
            self.last_tensile_line=self.lines
        # Nearby strings in an exception/stack region, not a proven stack or cause.
        if self.last_exception_line is not None and self.last_rocblas_line is not None and self.last_tensile_line is not None:
            p=(self.last_exception_line,self.last_rocblas_line,self.last_tensile_line)
            if max(p)-min(p)<=32 and self.lines==max(p):
                self.emit("nearby_rocblas_tensile_access_violation_signatures")
                self.last_exception_line=self.last_rocblas_line=self.last_tensile_line=None

    def observe_runtime(self,key,row):
        if key in ("runtime.request","runtime.progress"):
            self.last_context=row["ctx"]
            self.last_generation=row["gen"]
            self.stage="generation_observed"
            self.followthrough.runtime(key,row)
        elif key=="runtime.invalid":
            self.counts["malformed_runtime_marker"]+=1

    def summary(self):
        return dict(signature_counts=dict(sorted(self.counts.items())),
                    pathfix_launch_markers=self.launches,last_pathfix=self.last_pathfix,
                    last_engine_load_win32_code=self.last_engine_error,
                    last_observed_stage=self.stage,last_observed_context=self.last_context,
                    last_observed_generated=self.last_generation,recent_fault_signatures=list(self.recent),
                    checkpoint_observation_counts=dict(sorted(self.checkpoint_counts.items())),
                    restore_followthrough=self.followthrough.summary(),
                    recent_checkpoint_observations=list(self.checkpoints),
                    limitations=["Signals are observations in the supplied log, not proven root causes or proof of a crash-free run.",
                                 "Raw external error strings can occur in model text; verify the private original stack and process separately.",
                                 "Context at a fault is only the last preceding numeric marker, not a synchronized failure snapshot.",
                                 "Multiple launch markers may mean multiple processes or copied/repeated logs; aggregate throughput then mixes sessions.",
                                 "Checkpoint timing/trace observations depend on upstream log level and may describe the same restore; never sum them as restore events.",
                                 "No raw log text, paths, request IDs, model text or exception messages retained."])
