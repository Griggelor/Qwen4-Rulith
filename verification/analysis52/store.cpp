#include "tools/server/disk52.h"
#include <iostream>
int main(int argc, char ** argv) {
    if (argc != 3) return 1;
    char act;
    if (!(std::cin >> act)) return 1;
    q4r52::store store;
    if (!store.init(argv[1], argv[2], act=='c' ? "different" : "test")) return 2;
    q4r52::store other;
    if (other.init(argv[1], argv[2], "test")) return 3;
    std::vector<int32_t> tokens(2049, 42);
    tokens[act=='p' ? 1000 : 2048] = 170;
    std::vector<uint8_t> data;
    const std::vector<uint8_t> sample = {9,1,3,7,5};
    if (store.load(tokens, 2048, data)) {
        if (data != sample) return 4;
        std::cout << "hit\n";
    } else {
        if (act=='s' && !store.save(tokens, 2048, sample)) return 5;
        std::cout << (act=='s' ? "save" : "miss") << "\n";
    }
}
