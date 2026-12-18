#include "module.hpp"
#include <cassert>
#include <fstream>

using namespace outdoor::ticks;

int main(int argc,char** argv) {
    uint32_t storage[bytes/4]={};
    assert(!pack(storage));
    if (argc==1) return 0;
    std::ifstream archive(argv[1],std::ios::binary);
    auto dst=reinterpret_cast<char*>(storage);
    for (auto slice:slices) {
        archive.seekg(0x68D420+slice.offset);
        assert(archive.read(dst,slice.size));
        dst+=slice.size;
    }
    // Reject an altered bank before replacing offsets.
    storage[bytes/4-1]^=1;
    assert(!pack(storage));
    storage[bytes/4-1]^=1;
    assert(pack(storage));
    assert(storage[3]==waveBytes && storage[0x48/4]==54);
    for (unsigned i=0;i<54;++i) {
        const auto row=storage+0x4C/4+i*3;
        if (i<50) { assert(row[1]==~0u && !row[2]); continue; }
        const unsigned start=0x428+row[1];
        assert(start%32==0 && start<waveBytes && row[2]<=waveBytes-start);
        assert(storage[start/4]==0x56415743 && storage[start/4+3]==row[2]);
    }
    for (unsigned offset:{0u,0xA0u,0x1A0u})
        assert(storage[(waveBytes+offset)/4]==0x4B4E4243);
}
