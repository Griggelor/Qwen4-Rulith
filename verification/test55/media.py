"""Exercise the actual server_tokens media accessor with typed stand-ins and prefix clipping."""
from pathlib import Path
import tempfile, subprocess, sys
root=Path(sys.argv[1]).resolve()/'tools/server'
s=(root/'server-common.h').read_text()
a=s.index('    unsigned media55(')
b=s.index('    // find next media chunk',a)
code='''
#include "media55.h"
#include <cassert>
#include <map>
#include <memory>
#include <cstddef>
using namespace q4r55;
using std::size_t;
enum { MTMD_INPUT_CHUNK_TYPE_IMAGE=1,MTMD_INPUT_CHUNK_TYPE_AUDIO=2 };
int mtmd_input_chunk_get_type(const int * m){return *m;}
struct tokens {
    std::map<size_t,std::unique_ptr<int>> map_idx_to_media;
'''+s[a:b]+'''
};
int main(){
    tokens a;
    auto run=[&](size_t end,size_t prefix,bool df,bool audio_stream=false) {
        return decide(true,true,false,df,a.media55(end),a.media55(prefix),audio_stream);
    };
    assert(run(10,0,true).text);
    a.map_idx_to_media[0]=std::make_unique<int>(1);
    a.map_idx_to_media[8]=std::make_unique<int>(2);
    assert(a.media55(0)==0 && a.media55(8)==image && a.media55(9)==(image|audio));
    auto img=run(9,8,true);
    assert(!img.text && img.reused==image && img.suspend);
    assert(!run(9,8,false).suspend && !run(9,8,false).text);
    assert(!decide(true,true,false,true,0,image,false).text);
    assert(!decide(true,true,false,true,0,audio,false).text);
    a.map_idx_to_media.clear();
    assert(run(10,0,true).text && !run(10,0,true).suspend);
    assert(run(10,0,true,true).suspend);
    assert(!decide(false,true,false,true,0,0,false).text);
    assert(decide(true,false,true,false,0,0,false).text);
    a.map_idx_to_media[5]=nullptr;
    assert(a.media55(5)==0 && run(8,0,true).suspend);
}
'''
with tempfile.TemporaryDirectory() as d:
    unit=Path(d)/'media.cpp'
    unit.write_text(code)
    exe=unit.with_suffix('')
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(root),unit,'-o',exe],check=True)
    subprocess.run([exe],check=True)
print('PASS media selection, image at zero, audio, mixed prefix, clipping, opt-out, stale history')
