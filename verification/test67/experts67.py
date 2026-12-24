"""Install opt-in Test67 route reuse, paired prefill queues and full QKV tiles."""
from pathlib import Path

here=Path(__file__).resolve().parent

EXPERT=r'''
#ifdef GGML_USE_HIP
    static const bool e167=q4r67_trial("Q4R_NANO_E1_67");
    static const bool e267=q4r67_trial("Q4R_NANO_E2_67");
    if ((e167 || e267) && ids && !fusion && src0->type==GGML_TYPE_MXFP4 &&
            GGML_CUDA_CC_IS_RDNA3_5(dev.cc) && dev.warp_size==32 &&
            ne00==ne10 && ne01==ne0 && ne03==1 && ne13==1 && ne3==1 &&
            ggml_is_contiguous(src0) && ggml_is_contiguous(dst) && ne12==ncols_dst &&
            ids->ne[0]==10 && ids->ne[1]==ncols_dst && ggml_is_matrix(ids) &&
            ids->nb[1]%sizeof(int32_t)==0 &&
            q4r67_expert_shape(ne00,ne01,ne02,ncols_dst,nchannels_dst,nchannels_y,ids_stride,e167,e267)) {
        const bool compare67=q4r67_check(stream);
        const bool down67=ne00==4096;
        ggml_cuda_pool_alloc<q4r_q8_reuse_job> jobs67(ctx.pool(),ncols_dst*10);
        const auto run67=[&](auto cap_tag,auto down_tag) {
            constexpr int cap67=decltype(cap_tag)::value;
            constexpr bool second67=decltype(down_tag)::value;
            q4r_flash_q8_plan<cap67><<<1,64,0,stream>>>(ids_d,ids_stride,ncols_dst,jobs67.get());
            CUDA_CHECK(cudaGetLastError());
            q4r67_expert<cap67,second67><<<dim3(ne01/4,ncols_dst*10),dim3(32,4),0,stream>>>(
                (const block_mxfp4 *)src0->data,(const block_q8_1 *)src1_q8_1.get(),
                jobs67.get(),dst_d,stride_col_y,stride_channel_y);
            CUDA_CHECK(cudaGetLastError());
        };
        const auto side67=[&](auto tag) {
            if (down67) run67(tag,std::true_type{}); else run67(tag,std::false_type{});
        };
        if (ncols_dst==2) side67(std::integral_constant<int,2>{});
        else side67(std::integral_constant<int,4>{});
        static std::atomic<bool> seen67[2][5]{};
        if (!seen67[int(down67)][ncols_dst].exchange(true,std::memory_order_relaxed)) {
            fprintf(stderr,"Q4R_E67 enqueue=1 route=%s rows=%d slots=%d stride=%d check=%d\n",
                    down67?"w2":"w1",int(ncols_dst),int(ncols_dst*10),int(ids_stride),int(compare67));
        }
        if (compare67) {
            const int size67=int(ggml_nelements(dst));
            ggml_cuda_pool_alloc<float> reference67(ctx.pool(),size67);
            mul_mat_vec_q_switch_type(
                src0->data,src0->type,src1_q8_1.get(),ids_d,fusion_local,reference67.get(),ne00,
                ne01,ncols_dst,s01,stride_col_y,stride_col_dst,ne02,nchannels_y,nchannels_dst,s02,
                stride_channel_y,stride_channel_dst,ne03,ne3,s03,s13,s3,ids_stride,stream);
            CUDA_CHECK(cudaGetLastError());
            q4r67_compare(ctx,reference67.get(),dst_d,size67,down67?"w2":"w1",int(ncols_dst),stream);
        }
        return;
    }
#endif
'''

QKV=r'''
#ifdef GGML_USE_HIP
            static const bool p167=q4r67_trial("Q4R_NANO_P1_67");
            if (p167 && GGML_CUDA_CC_IS_RDNA3_5(cc) && ggml_cuda_info().devices[ctx.device].warp_size==32 &&
                    !fallback && !ids && !src0_b && !gate40 && !relu_sqr && J_best==128 &&
                    src0->type==GGML_TYPE_Q8_0 && prec_src1==GGML_PREC_Q8 && ne00==3072 && ne01==3072 &&
                    s01==96 && ne10_padded==3072 && ne11==ne1 &&
                    (ne11==512 || ne11==1024 || ne11==2048) &&
                    qkv->ne[0]==16896 && ggml_is_contiguous(qkv) && qkv->src[0]->src[1]->ne[0]==9216 &&
                    qkv->src[1]->ne[0]==4608) {
                const auto cfg67=ggml_cuda_mmq_get_config(GGML_TYPE_Q8_0,128,false,cc,GGML_PREC_Q8);
                if (cfg67.type==GGML_TYPE_Q8_0 && cfg67.I==128 && cfg67.nthreads==256 &&
                        !cfg67.stream_k && mmq_get_nbytes_shared(cfg67,cc)<=smpbo) {
                    const bool check67=q4r67_check(stream);
                    const int size67=int(ggml_nelements(qkv));
                    ggml_cuda_pool_alloc<float> shadow67(ctx.pool());
                    float * dst67=check67 ? shadow67.alloc(size67) : (float *)qkv->data;
                    q4r67_qkv<<<dim3(132,ne11/128),dim3(32,8),mmq_get_nbytes_shared(cfg67,cc),stream>>>(
                        args.x,(const char *)qkv->src[0]->src[1]->src[0]->data,
                        (const char *)qkv->src[1]->src[0]->data,args.y,dst67,int(ne11));
                    CUDA_CHECK(cudaGetLastError());
                    static std::atomic<bool> seen67[3]{};
                    if (!seen67[ne11==512 ? 0 : ne11==1024 ? 1 : 2].exchange(true,std::memory_order_relaxed))
                        fprintf(stderr,"Q4R_P1_67 enqueue=1 rows=%d grids=1 tile=128 check=%d\n",int(ne11),int(check67));
                    if (check67) {
                        auto ref67=args;
                        ref67.dst=(float *)qkv->data;
                        ref67.nrows_dst=qkv->ne[0];
                        for (const ggml_tensor * part67 : {dst,qkv->src[0]->src[1],qkv->src[1]}) {
                            ref67.x=(const char *)part67->src[0]->data;
                            ref67.nrows_x=part67->ne[0];
                            ggml_cuda_mul_mat_q_switch_type(ctx,ref67,stream,prec_src1);
                            ref67.dst+=ref67.nrows_x;
                        }
                        q4r67_compare(ctx,(const float *)qkv->data,dst67,size67,"qkv",int(ne11),stream);
                    }
                    return;
                }
            }
#endif
'''

QUEUE=r'''        static const bool p267=q4r67_trial("Q4R_NANO_P2_67") &&
                (!std::getenv("Q4R_NANO_W1_60") || q4r67_trial("Q4R_NANO_W1_60")) &&
                (!std::getenv("Q4R_TEST60") || q4r67_trial("Q4R_TEST60")) && !std::getenv("FORK_COMPACT_J") &&
                !std::getenv("Q4R_N5_MXFP4") && !std::getenv("Q4R_N5_LAYOUT");
        const bool split67=p267 && ne12>=17 && ne12<=2048 && ne00==768 && ne01==4096 && ne02==512 &&
                ne11==1 && routes==ne12*10 && GGML_CUDA_CC_IS_RDNA3_5(cc) &&
                ggml_cuda_info().devices[ctx.device].warp_size==32 && mxfp4_tail_width()==16;
        const bool check67=split67 && q4r67_check(stream);
        const bool split60=split67 || (pair54 && w1_60 && mxfp4_tail_width()==16 && GGML_CUDA_CC_IS_RDNA3_5(cc));'''

TAIL=r'''        if (split67) {
            static std::atomic<bool> seen67[4]{};
            const int bucket67=ne12==512 ? 0 : ne12==1024 ? 1 : ne12==2048 ? 2 : 3;
            if (!seen67[bucket67].exchange(true,std::memory_order_relaxed))
                fprintf(stderr,"Q4R_P2_67 enqueue=1 rows=%d pitch=64 lds=%zu short_lds=%zu check=%d\n",
                        int(ne12),lds,short_lds60,int(check67));
            const int size67=routes*768;
            ggml_cuda_pool_alloc<float> shadow67(ctx.pool());
            float * dst67=check67 ? shadow67.alloc(size67) : (float *)down->data;
            const auto queued67=[&](auto kernel,size_t bytes) {
                kernel<<<dim3(6,grid54),dim3(32,8),bytes,stream>>>(
                    (const char *)down->src[0]->data,(const int *)hidden.get(),args.ids_dst,args.expert_bounds,
                    descriptors.get(),capacity,dst67,routes);
                CUDA_CHECK(cudaGetLastError());
            };
            queued67(q4r67_w2<false>,lds);
            queued67(q4r67_w2<true>,short_lds60);
            if (check67) {
                // Use original descriptor order and original W1/W2 entry points on
                // the same quantized input. The consumer sees the reference output.
                mxfp4_up_pack<false,true><<<dim3(32,grid54),dim3(32,8),lds,stream>>>(
                    args.x,args.y,args.expert_bounds,descriptors.get(),(block_q8_1_mmq *)hidden.get(),
                    routes,min_width,capacity,false);
                CUDA_CHECK(cudaGetLastError());
                mxfp4_up_pack<true,true><<<dim3(32,grid54),dim3(32,8),lds,stream>>>(
                    args.x,args.y,args.expert_bounds,descriptors.get(),(block_q8_1_mmq *)hidden.get(),
                    routes,min_width,capacity,false);
                CUDA_CHECK(cudaGetLastError());
                down_tile(mul_mat_q_routed_compact<GGML_TYPE_MXFP4,64,false,GGML_PREC_Q8>);
                down_tile(mul_mat_q_routed_compact<GGML_TYPE_MXFP4,64,false,GGML_PREC_Q8,true>);
                q4r67_compare(ctx,(const float *)down->data,dst67,size67,"paired",int(ne12),stream);
            }
            return;
        }
'''

def install(src:Path):
    folder=src/'ggml/src/ggml-cuda'
    def read(name):
        return (here/name).read_text(encoding='utf-8')
    def one(s,a,b):
        if s.count(a)!=1:
            raise ValueError('expert anchor '+a[:60])
        return s.replace(a,b)
    def before(s,a,b):
        return one(s,a,b+'\n'+a)
    for name in ('mmvq.cu','mmq.cu'):
        path=folder/name
        raw=path.read_bytes()
        s=raw.decode().replace('\r\n','\n')
        if 'q4r67_compare_bits' in s:
            raise ValueError('double installation')
        common=read('experts67_check.cuh')
        if name=='mmvq.cu':
            s=before(s,'void ggml_cuda_mul_mat_vec_q(\n',common+read('experts67.cuh'))
            s=before(s,'    const bool reuse_shared_any = fusion_local.shared_up',EXPERT)
        else:
            s=before(s,'static void ggml_cuda_mul_mat_q_impl(\n',common+read('experts67_pp.cuh'))
            s=before(s,'            // Same K, quantizer, tile geometry and input.',QKV)
            s=one(s,'        const bool split60 = pair54 && w1_60 && mxfp4_tail_width()==16 && GGML_CUDA_CC_IS_RDNA3_5(cc);',QUEUE)
            s=one(s,'        if (pair54) {\n            up_tile(', '        if (pair54 || split67) {\n            up_tile(')
            s=before(s,'        down_tile(mul_mat_q_routed_compact<GGML_TYPE_MXFP4, 64, false, GGML_PREC_Q8>);',TAIL)
        path.write_bytes((s.replace('\n','\r\n') if b'\r\n' in raw else s).encode())
