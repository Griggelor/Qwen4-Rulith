"""Research-only rank candidate on exact post-Test18 QSA expansion source.

Preserve the actual matcher, alias guard, allocator dependencies, original
kernel and all four outputs. No production patch or default change.
"""
import argparse,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"research/expert_plan_integration"))
from stage import pinned,once,digest,replay,function
SOURCE="ggml/src/ggml-cuda/expand.cu"
BLOB="2a2657007404eec80f91f2811b4d0564c3f57a04"

def git_blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()

def candidate(raw):
    if git_blob(raw)!=BLOB:raise ValueError("reviewed original expansion source drift")
    s=raw.decode()
    h=pinned("research/qsa_native_ab/rank_model.hpp","ece8b932845cbd99b8ba8f39c7251382c273cc5e").decode()
    p=pinned("research/qsa_native_ab/probe.cu","1538df2966cf7ec1a2ba8bbc135b6ee2a7a705af").decode()
    kernel=function(p,"__global__ __launch_bounds__(256) void ranked_512(")
    kernel=once(kernel,"void ranked_512(","void q4r_ranked_512(")
    guard=(ROOT/"research/qsa_rank_integration/rank_guard.hpp").read_text(encoding="utf-8")
    if not h.startswith("#pragma once\n") or not guard.startswith("#pragma once\n"):
        raise ValueError("header anchor drift")
    s=once(s,"#include <string>\n","#include <string>\n#if defined(GGML_USE_HIP)\n#include <atomic>\n#include <vector>\n#include <cstring>\n"+h[len("#pragma once\n"):]+guard[len("#pragma once\n"):]+"#endif\n")
    gate=r'''#if defined(GGML_USE_HIP)
static bool q4r_rank_enabled() {
    static const bool enabled=[] {
        const char * e=getenv("Q4R_EXPERIMENTAL_QSA_RANK");
        return e && e[0]=='1' && e[1]=='\0';
    }();
    return enabled;
}
static bool q4r_rank_check() {
    static const bool enabled=[] {
        const char * e=getenv("Q4R_EXPERIMENTAL_QSA_RANK_CHECK");
        return e && e[0]=='1' && e[1]=='\0';
    }();
    return enabled;
}
'''
    s=once(s,"static auto * counts =",gate+kernel+"\n#endif\n\nstatic auto * counts =")
    anchor="""    ggml_cuda_kernel_launch(qsa_expand_complete_blocks_512, launch,
        (const char *)a.blocks->data, (const char *)a.scores->data, (const char *)a.cells->data,
        (const char *)a.tail->data, (char *)a.output->data, (char *)a.cast_blocks->data,
        (char *)a.cast_cells->data, (char *)a.expanded->data, layout);"""
    branch=r'''#if defined(GGML_USE_HIP)
    if (q4r_rank_enabled()) {
        const auto & dev=ggml_cuda_info().devices[ctx.device];
        const int band=q4r_rank_band(GGML_CUDA_CC_IS_RDNA3_5(dev.cc),dev.warp_size,
            a.scores->ne[0],a.output->ne[1],
            ggml_is_contiguous(a.blocks)&&ggml_is_contiguous(a.scores)&&ggml_is_contiguous(a.cells)&&
            ggml_is_contiguous(a.tail)&&ggml_is_contiguous(a.output)&&ggml_is_contiguous(a.cast_blocks)&&
            ggml_is_contiguous(a.cast_cells)&&ggml_is_contiguous(a.expanded),
            layout.block_row,layout.score_row,layout.cell_row,layout.tail_row,layout.output_row,
            layout.cast_block_row,layout.cast_cell_row,layout.expanded_row);
        if (band>=0) {
            const bool check=q4r_rank_check();
            const auto stream=ctx.stream();
            const size_t nq=size_t(a.output->ne[1]);
            auto run_rank=[&] {
                ggml_cuda_kernel_launch(q4r_ranked_512, launch,
                    (const char *)a.blocks->data,(const char *)a.scores->data,(const char *)a.cells->data,
                    (const char *)a.tail->data,(char *)a.output->data,(char *)a.cast_blocks->data,
                    (char *)a.cast_cells->data,(char *)a.expanded->data,layout);
                CUDA_CHECK(cudaGetLastError());
            };
            if (check) {
                // Check only, never synchronize or allocate temporary comparison
                // buffers in a captured graph. Original may leave malformed-ID
                // intermediate positions unwritten: seed both arms identically.
                const char * no_graph=getenv("GGML_CUDA_DISABLE_GRAPHS");
                if (!no_graph || no_graph[0]!='1' || no_graph[1]!='\0')
                    GGML_ABORT("Q4R QSA rank check requires GGML_CUDA_DISABLE_GRAPHS=1");
                hipStreamCaptureStatus cap=hipStreamCaptureStatusNone;
                CUDA_CHECK(hipStreamIsCapturing(stream,&cap));
                if (cap!=hipStreamCaptureStatusNone)GGML_ABORT("Q4R QSA rank check during capture");
                const size_t sizes[]={nq*layout.output_row,nq*layout.cast_block_row,
                    nq*layout.cast_cell_row,nq*layout.expanded_row};
                char * actual[]={(char *)a.output->data,(char *)a.cast_blocks->data,
                    (char *)a.cast_cells->data,(char *)a.expanded->data};
                const size_t total=sizes[0]+sizes[1]+sizes[2]+sizes[3];
                ggml_cuda_pool_alloc<char> reference(ctx.pool(),total);
                char * ref[4];size_t offset=0;
                for(int i=0;i<4;++i){
                    ref[i]=reference.get()+offset;offset+=sizes[i];
                    CUDA_CHECK(cudaMemcpyAsync(ref[i],actual[i],sizes[i],cudaMemcpyDeviceToDevice,stream));
                }
                ggml_cuda_kernel_launch(qsa_expand_complete_blocks_512,launch,
                    (const char *)a.blocks->data,(const char *)a.scores->data,(const char *)a.cells->data,
                    (const char *)a.tail->data,ref[0],ref[1],ref[2],ref[3],layout);
                CUDA_CHECK(cudaGetLastError());
                run_rank();
                // Compare exact logical bytes; no raw tensor values logged.
                std::vector<char> expected(total),got(total);
                CUDA_CHECK(cudaMemcpyAsync(expected.data(),reference.get(),total,cudaMemcpyDeviceToHost,stream));
                offset=0;
                for(int i=0;i<4;++i){
                    CUDA_CHECK(cudaMemcpyAsync(got.data()+offset,actual[i],sizes[i],cudaMemcpyDeviceToHost,stream));
                    offset+=sizes[i];
                }
                CUDA_CHECK(cudaStreamSynchronize(stream));
                if (memcmp(expected.data(),got.data(),total)!=0) {
                    fprintf(stderr,"Q4R_QSA_RANK_NATIVE_CHECK mismatch=1 blocks=%d queries=%zu\n",layout.n_blocks,nq);
                    GGML_ABORT("Q4R QSA rank four-output parity failed");
                }
            } else run_rank();
            // Bounded first observation per band/width, not call counts,
            // target/draft attribution, or proof of graph replay execution.
            static std::atomic<bool> seen[4][8]{},checked[4][8]{};
            if (!seen[band][nq-1].exchange(true,std::memory_order_relaxed))
                fprintf(stderr,"Q4R_QSA_RANK_NATIVE schema=1 launched=1 blocks=%d queries=%zu band=%d\n",layout.n_blocks,nq,band);
            if (check&&!checked[band][nq-1].exchange(true,std::memory_order_relaxed))
                fprintf(stderr,"Q4R_QSA_RANK_NATIVE_CHECK schema=1 pass=1 outputs=4 blocks=%d queries=%zu band=%d\n",layout.n_blocks,nq,band);
            return;
        }
    }
#endif
'''
    s=once(s,anchor,branch+anchor)
    return s.encode()

def stage_rank(tree):
    path=tree/SOURCE
    raw=path.read_bytes()
    out=candidate(raw)
    path.write_bytes(out)
    print("Q4R_QSA_RANK_STAGE PASS before="+digest(raw)+" after="+digest(out)+" default=OFF modified=1 physical_gpu=NOT_RUN",flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--disposable-engine-tree",type=Path,required=True)
    p.add_argument("--replay-test18",action="store_true")
    p.add_argument("--stage-candidate",action="store_true")
    a=p.parse_args()
    if not(a.replay_test18 or a.stage_candidate):p.error("explicit operation required")
    root=a.disposable_engine_tree.resolve()
    if a.replay_test18:replay(root)
    if a.stage_candidate:stage_rank(root)
if __name__=="__main__":main()
