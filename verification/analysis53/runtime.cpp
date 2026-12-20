// Isolated Windows oracle: the production alias must reject stock CPU ORT.
#include "ort53.h"
#include <iostream>
#include <stdexcept>

void require(bool v) { if (!v) throw std::runtime_error("ORT53 control failed"); }
struct cpu_oracle : q4r52::ort52_detail::runtime {
    bool init() {
        // Stock CPU ORT fails Vitis registration. Make new, unrestricted options
        // only in this test's separate runtime type, never in the production alias.
        if (q4r52::ort52_detail::runtime::init() || !api || !env || !options) return false;
        api->ReleaseSessionOptions(options); options = nullptr;
        return ok(api->CreateSessionOptions(&options));
    }
};
int main() {
    float x[] = {1,0,-1,2,1,0}, w[] = {1,2,3,4,5,6}, out[] = {7,8,9,10};
    bool hit = true;
    q4r53::session production;
    require(!production.project(x,w,out,3,2,2,hit) && !hit && out[0] == 7 && out[3] == 10);
    q4r53::detail::session_impl<cpu_oracle> control;
    require(control.project(x,w,out,3,2,2,hit) && !hit);
    require(out[0] == -2 && out[1] == -2 && out[2] == 4 && out[3] == 13);
    x[0] = 2;
    require(control.project(x,w,out,3,2,2,hit) && hit && out[0] == -1 && out[1] == 2);
    require(control.project(x,w,out,3,2,2,hit) && hit);
    w[0] = 2;
    require(control.project(x,w,out,3,2,2,hit) && !hit && out[0] == 1 && out[1] == 2);
    require(control.project(x,w,out,3,2,2,hit) && hit);
    require(control.project(x,w,out,3,1,2,hit) && !hit && out[0] == 1 && out[1] == 2);
    require(control.project(x,w,out,3,1,2,hit) && hit);
    out[0] = 123;
    require(!control.project(x,w,out,0,1,2,hit) && !hit && out[0] == 123);
    require(control.project(x,w,out,3,1,2,hit) && hit);
    std::cout << "PASS ORT53 production rejects CPU; isolated CPU cache reuse and invalidation" << std::endl;
}
