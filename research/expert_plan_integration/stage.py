"""Default-OFF direct-scan candidate on the exact reviewed Test18 source.

Developer disposable tree only. No package/export, no user-side script.
"""
import argparse,hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"instrumentation"))
sys.path.insert(0,str(ROOT/"research/dense_q8"))
from apply_trace import transform,digest
from check_patch_evidence import SPECS,check
from extract_helpers import function
SOURCE="ggml/src/ggml-cuda/mmvq.cu"
BASE="7dd14edf46b2175af532d9ca927710165ee3b038f336570a5bb7f712a861f224"
def pinned(path,sha):
    raw=(ROOT/path).read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()!=sha:
        raise ValueError("reviewed research source drift: "+path)
    return raw
def once(s,old,new):
    if s.count(old)!=1:raise ValueError("candidate source anchor drift")
    return s.replace(old,new,1)
def replay(tree):
    policy=json.loads(pinned("docs/engine-only-test-policy.json","26dae122c6985f108ffa118f27f75ed041349f08"))
    workflow=pinned(".github/workflows/windows-graph-trace.yml","997eda76833c9a07c0dee539e7a474a29bea8566").decode()
    order=re.findall(r"--spec instrumentation/([^\s]+) --report work/trace-audit/([^\s]+)",workflow)
    if len(order)!=len(SPECS) or {report:name for name,report in order}!=SPECS:
        raise ValueError("Test18 patch order/inventory drift")
    check(policy,ROOT/"instrumentation")
    # Validate entire chain in memory before writing any file.
    pending={}
    for name,report in order:
        spec=json.loads((ROOT/"instrumentation"/name).read_bytes())
        path=tree/spec["source"]
        data=pending[path] if path in pending else path.read_bytes()
        patched=transform(data,spec)
        if digest(patched)!=policy["patches"][report]["after_sha256"]:
            raise ValueError("Test18 patched source drift: "+name)
        pending[path]=patched
    if digest(pending[tree/SOURCE])!=BASE:raise ValueError("Test18 MMVQ identity mismatch")
    for path,raw in pending.items():path.write_bytes(raw)
    print("Q4R_DIRECT_SCAN_REPLAY PASS patches="+str(len(order))+" mmvq_sha256="+BASE,flush=True)
def candidate(raw):
    if digest(raw)!=BASE:raise ValueError("require exact post-Test18 MMVQ source")
    s=raw.decode()
    h=pinned("research/expert_plan/expert_plan.hpp","e4c65acef96df3edfcc5a552f55e0bae0e268cf8").decode()
    p=pinned("research/expert_plan/exact_probe.cu","736b8881c52ef6d8f7245e67fefc24704a4295c5").decode()
    helper=function(h,"template<class J>\nQ4R_HD inline int write_scan(")
    helper=once(helper,"Q4R_HD inline int write_scan(","static __host__ __device__ inline int q4r_direct_write_scan(")
    kernel=function(p,"template<int E,int P,int C> __global__ __launch_bounds__(P==8?C*8:C*16)\nvoid scan_direct(")
    kernel=once(kernel,"template<int E,int P,int C>","template<int P,int C>")
    kernel=once(kernel,"void scan_direct(","void q4r_direct_scan_plan(")
    if kernel.count("write_scan(")!=2:raise ValueError("direct scan caller drift")
    kernel=kernel.replace("write_scan(","q4r_direct_write_scan(")
    gate="""static bool q4r_direct_scan_enabled() {
    static const bool enabled=[] {
        const char * e=getenv("Q4R_EXPERIMENTAL_Q8_DIRECT_SCAN");
        return e && e[0]=='1' && e[1]=='\\0';
    }();
    return enabled;
}
"""
    anchor="static int q4r_q8_reuse_capacity(int tokens, bool enabled) {"
    geometry=(ROOT/"research/expert_plan_integration/dispatch_geometry.hpp").read_text(encoding="utf-8")
    s=once(s,anchor,helper+"\n\n"+kernel+"\n\n"+gate+"\n"+geometry+"\n"+anchor)
    anchor="""        ggml_cuda_pool_alloc<q4r_q8_reuse_job> jobs(ctx.pool(), ncols_dst*reuse_picks);
        if (flash_reuse) {"""
    # Keep the actual original launch sequence, not a reconstructed baseline.
    plan_prefix="        if (flash_reuse) {"
    plan_start=s.index(anchor)+len(anchor)
    launch_check="        CUDA_CHECK(cudaGetLastError());\n"
    plan_end=s.index(launch_check,plan_start)
    reference_plan=plan_prefix+s[plan_start:plan_end]
    if reference_plan.count("jobs.get()")!=6:
        raise ValueError("original planner launch inventory drift")
    replacement="""        ggml_cuda_pool_alloc<q4r_q8_reuse_job> jobs(ctx.pool(), ncols_dst*reuse_picks);
        // Research only, downstream of existing admission. No lowbit changes.
        const int q4r_direct_key = src0->type==GGML_TYPE_Q8_0 && !flash_lowbit && q4r_direct_scan_enabled()
            ? q4r_direct_scan_geometry(flash_q8,ne00,ne01,ne02,reuse_picks,nchannels_y,
                                      ncols_dst,capacity,fusion!=nullptr,reuse_shared_any)
            : -1;
        const bool q4r_direct_scan = q4r_direct_key >= 0;
        if (q4r_direct_scan) {
            if (check) {
                CUDA_CHECK(cudaMemsetAsync(jobs.get(),0xA5,
                    (size_t)ncols_dst*reuse_picks*sizeof(q4r_q8_reuse_job),stream));
            }
            if (flash_q8) {
                if (capacity==2) q4r_direct_scan_plan<10,2><<<1,32,0,stream>>>(ids_d,(int)ids_stride,(int)ncols_dst,jobs.get());
                else if (capacity==4) q4r_direct_scan_plan<10,4><<<1,64,0,stream>>>(ids_d,(int)ids_stride,(int)ncols_dst,jobs.get());
                else q4r_direct_scan_plan<10,8><<<1,128,0,stream>>>(ids_d,(int)ids_stride,(int)ncols_dst,jobs.get());
            } else {
                if (capacity==2) q4r_direct_scan_plan<8,2><<<1,16,0,stream>>>(ids_d,(int)ids_stride,(int)ncols_dst,jobs.get());
                else if (capacity==4) q4r_direct_scan_plan<8,4><<<1,32,0,stream>>>(ids_d,(int)ids_stride,(int)ncols_dst,jobs.get());
                else q4r_direct_scan_plan<8,8><<<1,64,0,stream>>>(ids_d,(int)ids_stride,(int)ncols_dst,jobs.get());
            }
        } else if (flash_reuse) {"""
    s=once(s,anchor,replacement)
    # Check only, after the exact existing no-capture guard. Differently
    # poisoned buffers ensure unwritten job fields cannot compare equal.
    check_plan="""        if (q4r_direct_scan && check) {
            static_assert(sizeof(q4r_q8_reuse_job)==10*sizeof(int),"exact job layout");
            const size_t count=(size_t)ncols_dst*reuse_picks;
            ggml_cuda_pool_alloc<q4r_q8_reuse_job> reference_jobs(ctx.pool(),count);
            CUDA_CHECK(cudaMemsetAsync(reference_jobs.get(),0x5A,count*sizeof(q4r_q8_reuse_job),stream));
"""
    check_plan+="".join("    "+line+"\n" for line in
        reference_plan.replace("jobs.get()","reference_jobs.get()").splitlines())
    check_plan+="""            CUDA_CHECK(cudaGetLastError());
            std::vector<q4r_q8_reuse_job> expected(count),got(count);
            CUDA_CHECK(cudaMemcpyAsync(expected.data(),reference_jobs.get(),count*sizeof(q4r_q8_reuse_job),cudaMemcpyDeviceToHost,stream));
            CUDA_CHECK(cudaMemcpyAsync(got.data(),jobs.get(),count*sizeof(q4r_q8_reuse_job),cudaMemcpyDeviceToHost,stream));
            CUDA_CHECK(cudaStreamSynchronize(stream));
            if (memcmp(expected.data(),got.data(),count*sizeof(q4r_q8_reuse_job))!=0) {
                fprintf(stderr,"Q4R_Q8_DIRECT_SCAN_PLAN_CHECK mismatch=1 key=%d\\n",q4r_direct_key);
                GGML_ABORT("Q4R direct-scan planner bitwise parity failed");
            }
        }
"""
    check_anchor=reference_plan[len(plan_prefix):]+launch_check
    s=once(s,check_anchor,check_anchor+check_plan)
    # This point is after the unchanged native planner launch/check and all
    # actual reuse MMVQ/check branches, not a graph matcher/admission marker.
    anchor="""        if (flash_lowbit) {
            static std::atomic<bool> lowbit_logged[4][2][7]{},lowbit_checked[4][2][7]{};"""
    evidence="""        if (q4r_direct_scan) {
            static std::atomic<bool> seen[Q4R_DIRECT_SCAN_KEYS]{}, checked_scan[Q4R_DIRECT_SCAN_KEYS]{};
            const int family=flash_q8?1:0, mode=reuse_shared_any?2:fusion?1:0;
            if (!seen[q4r_direct_key].exchange(true,std::memory_order_relaxed))
                fprintf(stderr,"Q4R_Q8_DIRECT_SCAN schema=3 launched=1 family=%d K=%lld M=%lld tokens=%lld capacity=%d mode=%d channels=%lld experts=%lld picks=%d ids_stride=%lld key=%d\\n",
                        family,(long long)ne00,(long long)ne01,(long long)ncols_dst,capacity,mode,
                        (long long)nchannels_y,(long long)ne02,reuse_picks,(long long)ids_stride,q4r_direct_key);
            if (check && !checked_scan[q4r_direct_key].exchange(true,std::memory_order_relaxed))
                fprintf(stderr,"Q4R_Q8_DIRECT_SCAN_CHECK schema=3 pass=1 planner=1 output=1 family=%d K=%lld M=%lld tokens=%lld capacity=%d mode=%d channels=%lld experts=%lld picks=%d ids_stride=%lld key=%d\\n",
                        family,(long long)ne00,(long long)ne01,(long long)ncols_dst,capacity,mode,
                        (long long)nchannels_y,(long long)ne02,reuse_picks,(long long)ids_stride,q4r_direct_key);
        }
"""
    s=once(s,anchor,evidence+anchor)
    return s.encode()
def stage(tree):
    path=tree/SOURCE
    raw=path.read_bytes()
    out=candidate(raw)
    path.write_bytes(out)
    print("Q4R_DIRECT_SCAN_STAGE PASS before="+digest(raw)+" after="+digest(out)+" default=OFF modified=1 physical_gpu=NOT_RUN",flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--disposable-engine-tree",type=Path,required=True)
    p.add_argument("--replay-test18",action="store_true")
    p.add_argument("--stage-candidate",action="store_true")
    a=p.parse_args()
    if not(a.replay_test18 or a.stage_candidate):p.error("explicit operation required")
    root=a.disposable_engine_tree.resolve()
    if a.replay_test18:replay(root)
    if a.stage_candidate:stage(root)
if __name__=="__main__":main()
