#include "q4r_mask_tile.hpp"
#include "q4r_cache_rearm.hpp"
#include <algorithm>
#include <array>
#include <cassert>
#include <bitset>
#include <iostream>
#include <random>
#include <set>
#include <vector>
struct Cell{int pos=-1,x=0,y=0;std::bitset<2> owners;};
struct Cells{
    std::vector<Cell> v;std::set<std::pair<int,unsigned>> p;
    unsigned size()const{return v.size();}
    unsigned get_used()const{unsigned n=0;for(auto&c:v)n+=c.pos>=0;return n;}
    const auto&seq_pos_cells(int)const{return p;}
    unsigned seq_cell_count(int)const{return p.size();}
    bool is_empty(unsigned i)const{return v[i].pos<0;}
    int pos_get(unsigned i)const{return v[i].pos;}
    bool seq_has(unsigned i,int s)const{return v[i].owners.test(s);}
    auto seq_get_all(unsigned i)const{return v[i].owners;}
    const auto&ext_get(unsigned i)const{return v[i];}
};
int main(){
    std::mt19937 rng(1151);unsigned count=0;
    // Raw 32-bit mask payloads (including NaN and signed zero) are copied unchanged.
    for(int n:{32768,32769,135515,200000,262144})for(int rows:{1,3,8})for(int np:{1,2115,2304}){
        std::vector<uint32_t> mask(size_t(n)*rows),a(mask.size(),0xff800000),b(a);
        for(auto& x:mask)x=rng();
        for(int row=0;row<rows;++row){
            std::vector<int32_t> p(np);for(auto& x:p)x=int32_t(rng()%(n+100))-50;
            p.front()=n-1;if(np>2){p[1]=0;p[2]=0;}
            for(auto x:p)if(x>=0&&x<n)a[size_t(row)*n+x]=mask[size_t(row)*n+x];
            for(int start=0;start<n;start+=q4r_mask_tile::tile){
                std::array<uint32_t,q4r_mask_tile::words> bits{};
                for(auto x:p)if(q4r_mask_tile::in_tile(x,start,n)){unsigned k=x-start;bits[k/32]|=1u<<(k%32);}
                for(int k=0;k<q4r_mask_tile::tile&&start+k<n;++k)
                    if(bits[k/32]&(1u<<(k%32)))b[size_t(row)*n+start+k]=mask[size_t(row)*n+start+k];
            }
        }
        assert(a==b);++count;
    }
    assert(q4r_mask_tile::admit(true,true,true,true,135515,1,2115));
    assert(!q4r_mask_tile::admit(true,true,false,true,135515,1,2115));
    assert(!q4r_mask_tile::admit(true,true,true,false,135515,1,2115));
    assert(!q4r_mask_tile::admit(true,false,true,true,135515,1,2115));
    assert(!q4r_mask_tile::admit(true,true,true,true,135515,9,2115));
    assert(!q4r_mask_tile::admit(false,true,true,true,135515,1,2115));
    Cells c;c.v.resize(8);for(int i=0;i<4;++i){c.v[i]={i,i,i,1};c.p.insert({i,unsigned(i)});}
    auto d=c;assert(q4r_rearm::scalar_prefix(c,d,true));
    d.v[1].x=0;assert(!q4r_rearm::scalar_prefix(c,d,true));d=c;
    d.v[1].owners=3;assert(!q4r_rearm::scalar_prefix(c,d,true));d=c;
    d.v[7]={0,0,0,2};assert(!q4r_rearm::scalar_prefix(c,d,true));d=c;
    d.p.erase({2,2});assert(!q4r_rearm::scalar_prefix(c,d,true));d=c;
    d.v[1].pos=2;assert(!q4r_rearm::scalar_prefix(c,d,true));
    auto gap=c;gap.p.erase({1,1});gap.v[1]={};assert(!q4r_rearm::scalar_prefix(gap,gap,true));
    assert(q4r_rearm::check_edit(true,true,true,true,100, -1,4195));
    assert(!q4r_rearm::check_edit(true,true,true,true,100,-1,4194));
    assert(!q4r_rearm::check_edit(true,true,true,true,100,200,10000));
    std::cout<<"Q4R_MASK_REARM_HOST PASS mask_cases="<<count<<" cache_negative_cases=6 physical_gpu=NOT_RUN\n";
}
