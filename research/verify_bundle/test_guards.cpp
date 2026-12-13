#include "rank_order.hpp"
#include "wide_pair_guard.hpp"
#include <cassert>
#include <array>
#include <iostream>
#include <tuple>
#include <vector>
struct Cell { int p,y,x,id; bool operator==(const Cell& b) const {return std::tie(p,y,x,id)==std::tie(b.p,b.y,b.x,b.id);} };
int main(){
    auto less=[](const Cell&a,const Cell&b){return std::tie(a.p,a.y,a.x)<std::tie(b.p,b.y,b.x);};
    const std::vector<Cell> cells={{0,0,0,0},{1,1,1,1},{1,1,2,2},{1,2,1,3},{3,3,3,4},{3,3,3,5},{9,9,9,6}};
    std::array<int,7> perm={0,1,2,3,4,5,6};
    int cases=0;
    do{
        for(bool enabled:{false,true}){
            std::vector<Cell> a;for(auto i:perm)a.push_back(cells[i]);
            auto b=a;std::sort(b.begin(),b.end(),less);
            assert(!q4r_sort_strict_or_reference(a,less,enabled)); // equal key always forces reference
            assert(a==b);++cases;
        }
    }while(std::next_permutation(perm.begin(),perm.end()));
    auto a=cells;a.erase(a.begin()+5);auto b=a;
    assert(q4r_sort_strict_or_reference(a,less,true)&&a==b);
    std::reverse(a.begin(),a.end());assert(!q4r_sort_strict_or_reference(a,less,true)&&a==b);
    assert(!q4r_sort_strict_or_reference(a,less,false)&&a==b);
    std::vector<Cell> empty;assert(q4r_sort_strict_or_reference(empty,less,true));
    std::vector<Cell> one={cells[0]};assert(q4r_sort_strict_or_reference(one,less,true));
    int guards=0;
    for(int nb:{0,2048,8191,8192,8193,32768,65535,65536,65537})
        for(int nq=0;nq<=9;++nq)for(bool p:{false,true})for(bool w:{false,true}){
            const bool expected=p&&w&&nb>=8192&&nb<=65536&&nq>=5&&nq<=8;
            assert(q4r_wide_pair_shape(nb,nq,p,w)==expected);++guards;
        }
    std::cout<<"Q4R_VERIFY_HOST PASS rank_cases="<<cases+5<<" wide_pair_cases="<<guards<<" physical_gpu=NOT_RUN\n";
}
