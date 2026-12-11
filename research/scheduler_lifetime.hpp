#pragma once
#include "ggml.h"
#include "ggml-backend.h"
#include "ggml-backend-impl.h"
#include "ggml-cpu.h"
#include "ggml-impl.h"
#include <algorithm>
#include <functional>
#include <stdexcept>
#include <utility>
#include <vector>

// Single actual CPU backend with a research-only optimize callback. Tests
// pinned scheduler dependency collection, graph_copy and gallocr, not HIP.
class Q4rSchedulerAllocation {
    ggml_backend_t backend_=nullptr;
    ggml_backend_sched_t sched_=nullptr;
    ggml_cgraph* split_=nullptr;
    ggml_backend_graph_optimize_params* params_=nullptr;
    std::function<void(ggml_cgraph*,Q4rSchedulerAllocation&)> plan_;
    inline static thread_local Q4rSchedulerAllocation* active_=nullptr;
    size_t callbacks_=0,dependencies_=0;
    static void optimize(ggml_backend_t backend,ggml_cgraph* split,ggml_backend_graph_optimize_params* params) {
        auto* self=active_;
        if(!self||self->backend_!=backend||!split||!params||!params->add_alloc_dep)
            throw std::logic_error("unexpected scheduler optimize callback");
        ++self->callbacks_;
        self->split_=split;self->params_=params;
        self->plan_(split,*self);
        self->split_=nullptr;self->params_=nullptr;
    }
public:
    Q4rSchedulerAllocation(){
        backend_=ggml_backend_cpu_init();
        if(!backend_)throw std::runtime_error("CPU backend init");
        backend_->iface.graph_optimize=optimize;
        sched_=ggml_backend_sched_new(&backend_,nullptr,1,512,false,false);
        if(!sched_){ggml_backend_free(backend_);throw std::runtime_error("scheduler init");}
    }
    ~Q4rSchedulerAllocation(){ggml_backend_sched_free(sched_);ggml_backend_free(backend_);}
    Q4rSchedulerAllocation(const Q4rSchedulerAllocation&)=delete;
    Q4rSchedulerAllocation&operator=(const Q4rSchedulerAllocation&)=delete;
    void keep(ggml_tensor* until,const std::vector<ggml_tensor*>& inputs) {
        if(!split_||!params_||!until||inputs.empty()||
           std::find(split_->nodes,split_->nodes+split_->n_nodes,until)==split_->nodes+split_->n_nodes)
            throw std::invalid_argument("dependency endpoint not in actual split");
        for(auto* t:inputs){
            if(!t)throw std::invalid_argument("null dependency");
            params_->add_alloc_dep(params_->user_data,t,until);++dependencies_;
        }
    }
    void allocate(ggml_cgraph* graph,std::function<void(ggml_cgraph*,Q4rSchedulerAllocation&)> plan) {
        if(active_||callbacks_)throw std::logic_error("single allocation per fixture");
        plan_=std::move(plan);active_=this;
        bool ok=false;
        try{ok=ggml_backend_sched_alloc_graph(sched_,graph);}
        catch(...){active_=nullptr;split_=nullptr;params_=nullptr;throw;}
        active_=nullptr;
        if(!ok||callbacks_!=1||ggml_backend_sched_get_n_splits(sched_)!=1)
            throw std::runtime_error("single-backend scheduler allocation/optimize contract");
    }
    size_t bytes()const{return ggml_backend_sched_get_buffer_size(sched_,backend_);}
    size_t dependencies()const{return dependencies_;}
    size_t callbacks()const{return callbacks_;}
};
