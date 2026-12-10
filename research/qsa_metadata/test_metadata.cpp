#include "metadata.hpp"
#include <cassert>
#include <cstdio>
#include <limits>
#include <random>
#include <vector>
using namespace q4r_meta;
int main(){
    // Exhaustive admitted scalar domain, including the FP32 +1 boundary.
    for(int32_t i=-1;i<max_cells;++i){
        auto a=direct(i,true),b=reference(i,true);
        assert(a.row==b.row&&a.mask==b.mask);
        auto p=direct(i,false);assert(p.row==0&&p.mask==masked);
    }
    assert(!valid_index(-2,max_cells)&&!valid_index(max_cells,max_cells));
    assert(!admitted(width,padded,1,2*padded-1));
    assert(!admitted(width,padded,9,max_cells)&&!admitted(width,padded,1,max_cells+1));
    assert(admitted(width,padded,1,2*padded)&&admitted(width,padded,8,max_cells));
    const float nan=std::numeric_limits<float>::quiet_NaN(),inf=std::numeric_limits<float>::infinity();
    const float scores[]={-inf,-2.f,-1.f,std::nextafter(-1.f,0.f),-0.f,0.f,1.f,inf,nan};
    int expanded=0;
    for(float s:scores)for(int cell:{-1,0,1,2303,262143,max_cells-1}){
        assert(expand_cell(cell,s)==expand_reference(cell,s));++expanded;
    }
    std::mt19937 rng(642);int rows=0;
    for(int nq=1;nq<=8;++nq)for(int rep=0;rep<128;++rep){
        std::vector<int32_t> input(nq*width);
        for(auto &x:input)x=(rng()%5==0)?-1:int(rng()%max_cells);
        for(int q=0;q<nq;++q)for(int i=0;i<padded;++i){
            int x=i<width?input[q*width+i]:-1;
            auto a=direct(x,i<width),b=reference(x,i<width);
            assert(a.row==b.row&&a.mask==b.mask);++rows;
        }
    }
    int full=0;
    for(int nb:{8192,50000,65536})for(int nq=1;nq<=8;++nq)for(int rep=0;rep<4;++rep){
        std::vector<int32_t> blocks(nq*block_budget),cells(nb*ratio),tail(nq*(ratio-1));
        std::vector<float> score(nq*nb);
        for(auto &x:cells)x=rng()%5==0?-1:int(rng()%max_cells);
        for(auto &x:tail)x=rng()%3==0?-1:int(rng()%max_cells);
        for(auto &x:score)x=scores[rng()%(sizeof(scores)/sizeof(scores[0]))];
        // Strictly ordered unique IDs, deliberately noncontiguous.
        for(int q=0;q<nq;++q)for(int b=0;b<block_budget;++b)
            blocks[q*block_budget+b]=b*(nb/block_budget)+int(rng()%(nb/block_budget));
        for(int q=0;q<nq;++q)for(int j=0;j<block_budget;++j){
            int32_t got[ratio];
            grouped_block(blocks.data(),score.data(),cells.data(),nb,q,j,got);
            int b=blocks[q*block_budget+j];
            for(int k=0;k<ratio;++k)assert(got[k]==expand_reference(cells[b*ratio+k],score[q*nb+b]));
        }
        for(int q=0;q<nq;++q)for(int i=0;i<width;++i){
            int32_t expected;
            if(i<block_budget*ratio){
                int b=blocks[q*block_budget+i/ratio];
                expected=expand_reference(cells[b*ratio+i%ratio],score[q*nb+b]);
            }else expected=tail[q*(ratio-1)+i-block_budget*ratio];
            assert(expanded_at(blocks.data(),score.data(),cells.data(),tail.data(),nb,q,i)==expected);
            ++full;
        }
    }
    std::printf("Q4R_QSA_BLOCK_HOST selected_entries=%d PASS\n",full);
    std::printf("Q4R_QSA_METADATA_HOST scalar=%d padded_entries=%d expansion=%d PASS\n",max_cells+1,rows,expanded);
}
