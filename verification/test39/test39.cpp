#include "lex37.h"
#include <cassert>
#include <memory>
#include <vector>
using q4r37::lexicon;
int main() {
  auto x=std::make_unique<lexicon>(); int out[3]{};
  std::vector<int> h={-1,1,2,3,4,5,6,-1,1,2,3,4,5,6,-1,1,2};
  int n=x->predict(h,3,3,out,true);
  assert(n==3 && out[0]==4 && out[1]==5 && out[2]==6);
  x->clear(); h={-1,1,2,3,4,-1,1,2,3,5,-1,1,2};
  assert(x->predict(h,3,3,out,true)==0);
  x->clear(); h={-1,1,2,-1,3,4,-1,1,2,-1,3,4,-1,1,2};
  assert(x->predict(h,3,3,out,true)==0);
  x->clear(); h.assign(16384,7);
  assert(x->predict(h,7,3,out,true)==3);
  assert(x->evidence.observations<=4*16384);
  auto prev=x->evidence.observations; h.insert(h.end(),1000,7);
  assert(x->predict(h,7,3,out,true)==3);
  assert(x->evidence.observations-prev<=4*128);
}
