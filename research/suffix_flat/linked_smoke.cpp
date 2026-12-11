// Linked to actual llama-common, not a reimplemented dispatcher. No model.
#include "ggml.h"
#include "speculative.h"
#include "ngram-map.h"
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <cstring>
static void require(bool b){if(!b)throw std::runtime_error("linked suffix parity");}
int main(int argc,char**argv){
    try{
        if(argc!=2)throw std::invalid_argument("expected off/on");
        bool enabled=std::string(argv[1])=="on";
        const char* setting=std::getenv("Q4R_EXPERIMENTAL_HYBRID_SUFFIX");
        require(enabled==(setting&&std::strcmp(setting,"1")==0));
        // The model-free test bypasses llama_backend_init(). On Windows
        // GGML's performance clock divides by timer_freq initialized only
        // by ggml_time_init(); Linux uses clock_gettime directly.
        std::cout<<"Q4R_HYBRID_LINKED_PHASE timer_init"<<std::endl;
        ggml_time_init();
        const int64_t clock0=ggml_time_us(),clock1=ggml_time_us();
        require(clock0>=0&&clock1>=clock0);
        std::cout<<"Q4R_HYBRID_LINKED_PHASE timer_ready"<<std::endl;
        common_params_speculative cfg;
        cfg.types={COMMON_SPECULATIVE_TYPE_NGRAM_SIMPLE};
        cfg.ngram_simple.size_n=4;cfg.ngram_simple.size_m=8;cfg.ngram_simple.min_hits=1;
        common_speculative_ptr spec(common_speculative_init(cfg,2));
        require(bool(spec));
        std::cout<<"Q4R_HYBRID_LINKED_PHASE spec_ready"<<std::endl;
        common_ngram_simple_config baseline{4,8};
        llama_tokens hist[2],result[2],expected[2];
        std::vector<std::vector<llama_token_data>> q;
        common_speculative_sample_params sample{};
        for(int s=0;s<2;++s){
            for(int i=0;i<101;++i)hist[s].push_back((i+s)%11);
            common_speculative_begin(spec.get(),s,hist[s]);
        }
        std::cout<<"Q4R_HYBRID_LINKED_PHASE begin_ready"<<std::endl;
        int checks=0,nonempty=0;
        for(int step=0;step<600;++step){
            for(int s=0;s<2;++s){
                auto& h=hist[s];auto& dp=common_speculative_get_draft_params(spec.get(),s);
                if(step%17==0)h[3]^=1;
                if(step%19==0)h.erase(h.begin(),h.begin()+3);
                if(step%23==0)h.resize(24);
                if(step%29==0)common_speculative_begin(spec.get(),s,h);
                result[s].clear();expected[s].clear();
                dp={};dp.drafting=(step+s)%7!=0;dp.n_max=step%8+1;
                dp.pos0=llama_pos(h.size());dp.id_last=(step+s)%11;dp.prompt=&h;dp.result=&result[s];
                if(step%31==0)dp.pos0++;
                if(step%37==0)dp.result_q=&q;
                if(step%41==0)dp.sample=&sample;
                if(!dp.drafting)continue;
                auto old=common_ngram_simple_draft(baseline,h,dp.id_last);
                if(old.size()>size_t(dp.n_max))old.resize(dp.n_max);
                expected[s]=old;

            }
            common_speculative_draft(spec.get());
            for(int s=0;s<2;++s){
                auto& dp=common_speculative_get_draft_params(spec.get(),s);
                require(!dp.drafting&&result[s]==expected[s]&&q.empty());
                ++checks;nonempty+=!result[s].empty();
                int accepted=std::min(int(result[s].size()),step%5);
                if(!result[s].empty())common_speculative_accept(spec.get(),s,uint16_t(accepted));
                // Actual authoritative input next cycle, not inferred from count.
                hist[s].push_back(dp.id_last);
                hist[s].insert(hist[s].end(),result[s].begin(),result[s].begin()+accepted);
                hist[s].push_back(99+s);
            }
        }
        require(nonempty>0);
        // Actual API calls at long authoritative text histories exercise all
        // three routes. Original simple remains independent per call.
        for(int kind=0;kind<3;++kind){
            auto& p=hist[0];p.resize(200000);
            for(size_t i=0;i<p.size();++i)
                p[i]=kind==0?int(i%11):kind==1?int(i+100):i%2?0:int(i/2+1);
            common_speculative_begin(spec.get(),0,p);
            for(int j=0;j<8;++j){
                auto& dp=common_speculative_get_draft_params(spec.get(),0);
                result[0].clear();dp={};dp.drafting=true;dp.n_max=1+j%8;
                dp.pos0=llama_pos(p.size());dp.id_last=kind==0?int(p.size()%11):kind==1?250000:0;
                dp.prompt=&p;dp.result=&result[0];
                auto expected=common_ngram_simple_draft(baseline,p,dp.id_last);
                if(expected.size()>size_t(dp.n_max))expected.resize(dp.n_max);
                common_speculative_draft(spec.get());
                require(!dp.drafting&&result[0]==expected);++checks;
                if(!result[0].empty())common_speculative_accept(spec.get(),0,0);
            }
        }
        // Destruction emits only bounded aggregate research route counts.
        spec.reset();
        require(checks==1224);
        std::cout<<"Q4R_HYBRID_LINKED PASS mode="<<(enabled?"on":"off")<<" cases="<<checks
                 <<" physical_gpu=NOT_RUN\n";
        return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
