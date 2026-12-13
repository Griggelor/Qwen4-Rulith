#include "q4r_ranked_shadow.hpp"
#include <cassert>
#include <iostream>
using namespace q4r_ranked_shadow;
int main(){
    Shadow s;
    int32_t members[]={0,1,2,3,4,5,6,7};
    int32_t pos[]={0,4,0,4,0,4,0,4};
    int32_t reps[]={0,4};
    int64_t write[]={8};
    auto observe=[&](uint32_t off=0){
        assert(s.observe(members,pos,reps,2,2,off,16,true,1));
        return s.submitted();
    };
    s.begin(64);assert(s.write(write,1));auto o=observe();assert(o.present&&o.hits==0&&o.dirty==2);
    s.begin(64);assert(s.write(write,1));assert(s.write(write,1));o=observe();assert(o.hits==2&&o.dirty==0);
    s.trim(0,7,-1);write[0]=7;s.begin(64);assert(s.write(write,1));o=observe();assert(o.hits==1&&o.dirty==1);
    write[0]=8;s.begin(64);assert(s.write(write,1));pos[3]=9;o=observe();assert(o.hits==1&&o.dirty==1);
    s.begin(64);assert(s.write(write,1));std::swap(members[0],members[1]);o=observe();assert(o.hits==1&&o.dirty==1);
    s.begin(64);assert(s.write(write,1));o=observe(16);assert(o.hits==0&&o.dirty==2);
    s.begin(64);assert(s.write(write,1));assert(s.observe(members,pos,reps,2,2,16,16,true,1));
    // Abort/failure before next(): no previous hypothetical cache may be trusted.
    s.invalidate();s.begin(64);assert(s.write(write,1));o=observe(16);assert(o.hits==0);
    s.begin(64);assert(s.write(write,1));s.trim(0,0,-1);assert(!s.active());
    s.begin(64);assert(s.write(write,1));members[1]=members[0];assert(!s.observe(members,pos,reps,2,2,0,16,true,1));assert(!s.active());
    members[1]=0;
    s.begin(64);assert(s.write(write,1));int64_t different[]={9};assert(!s.write(different,1));assert(!s.active());
    s.begin(64);assert(s.write(write,1));reps[0]=15;assert(!s.observe(members,pos,reps,2,2,0,16,true,1));
    reps[0]=0;
    s.begin(64);assert(s.write(write,1));s.submitted(); // known raw write, no QSA observation
    s.begin(64);assert(s.write(write,1));o=observe();assert(o.hits==0&&o.dirty==2);
    s.begin(64);s.submitted();s.begin(64);assert(s.write(write,1));o=observe();assert(o.hits==0);
    s.begin(64);assert(!s.write(nullptr,1));s.begin(64);int64_t bad[]={64};assert(!s.write(bad,1));
    std::cout<<"Q4R_RANKED_SHADOW_HOST PASS lifecycle_cases=15 physical_gpu=NOT_RUN\n";
}
