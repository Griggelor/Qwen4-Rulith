// Exercise the real process-wide option parser, one case per process.
#include <cstdint>
#include <cstdlib>
#include <iostream>
enum ggml_type { GGML_TYPE_MXFP4 };
#define GGML_CUDA_CC_IS_RDNA3_5(cc) ((cc) == 1)
#include "experts40.h"
int main(int argc, char ** argv) {
    if (argc != 3) return 2;
    return q4r_pair54_rows(std::atoll(argv[1])) == (std::atoi(argv[2]) != 0) ? 0 : 1;
}
