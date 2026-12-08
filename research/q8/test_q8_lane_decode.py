"""Cross-language differential tests: exact production Python codec vs lane decoder."""
import random
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from q8_tile_probe import RAW, PALETTE4, HIGH3, pad16, packed_tile, encode_tile, decode_tile

CPP=r"""
#include "q8_lane_decode.hpp"
#include <iostream>
#include <vector>
int main() {
    uint32_t n=0,size=0;
    while(std::cin.read(reinterpret_cast<char*>(&n),4)) {
        if(!std::cin.read(reinterpret_cast<char*>(&size),4)||n<1||n>1024||size>100000) return 1;
        std::vector<uint8_t> tile(size);
        if(!std::cin.read(reinterpret_cast<char*>(tile.data()),size)) return 2;
        for(uint32_t b=0;b<n;++b) {
            uint8_t out[34]={};
            for(int g=0;g<4;++g) {
                auto x=q4r_q8::decode_group(tile.data(),n,b,g);
                out[0]=uint8_t(x.scale);out[1]=uint8_t(x.scale>>8);
                for(int i=0;i<4;++i) {
                    out[2+8*g+i]=uint8_t(x.lo>>(8*i));
                    out[6+8*g+i]=uint8_t(x.hi>>(8*i));
                }
            }
            std::cout.write(reinterpret_cast<char*>(out),34);
        }
    }
    return std::cin.eof()?0:3;
}
"""
class LaneTests(unittest.TestCase):
    def test_exact_lane_decode(self):
        rng=random.Random(719)
        cases=[]
        for n in (1,2,7,31,32,127,128,129,1023,1024):
            for style in range(6):
                raw=bytearray()
                for b in range(n):
                    raw+=struct.pack("<H",rng.randrange(65536))
                    for i in range(32):
                        if style==0: v=rng.randrange(256)
                        elif style==1: v=rng.randrange(15) if rng.random()<.92 else rng.randrange(256)
                        elif style==2: v=rng.randrange(112) if rng.random()<.92 else rng.randrange(256)
                        elif style==3: v=(i+b)%256
                        elif style==4: v=255
                        else: v=(i*17+b*13)%256
                        raw.append(v)
                raw=bytes(raw)
                for data in (pad16(bytes([RAW])+raw),packed_tile(raw,PALETTE4),
                             packed_tile(raw,HIGH3),encode_tile(raw)):
                    self.assertEqual(decode_tile(data,n),raw)
                    cases.append((n,data,raw))
        with tempfile.TemporaryDirectory() as d:
            src,exe=Path(d)/"test.cpp",Path(d)/"test"
            src.write_text(CPP)
            subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",
                            "-I",str(Path(__file__).parent),str(src),"-o",str(exe)],check=True)
            data=b"".join(struct.pack("<II",n,len(tile))+tile for n,tile,_ in cases)
            got=subprocess.run([str(exe)],input=data,capture_output=True,check=True).stdout
            self.assertEqual(got,b"".join(raw for _,_,raw in cases))
        self.assertEqual(len(cases),240)

if __name__=="__main__":
    unittest.main()
