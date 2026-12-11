#pragma once
#if defined(__HIPCC__)
#define Q4R_HD __host__ __device__ __forceinline__
#else
#define Q4R_HD inline
#endif
namespace q4r_compact {
// flags contains n initialized 0/1 entries in original slot order.
Q4R_HD int prefix(const int*flags,int end){int r=0;for(int i=0;i<end;++i)r+=flags[i];return r;}
Q4R_HD int task_row(int task,int rowgroups){return task%rowgroups;}
Q4R_HD int task_slot(int task,int rowgroups,const int*active){return active[task/rowgroups];}
// Shared task is a synthetic sentinel outside the routed job buffer.
Q4R_HD int task_slot_shared(int task,int rowgroups,const int*active,int groups,int sentinel){
    const int job=task/rowgroups;return job==groups?sentinel:active[job];
}
}
#undef Q4R_HD
