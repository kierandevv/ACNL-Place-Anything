#include "module.hpp"
#include <cassert>
#include <fstream>

using namespace outdoor::effectsData;

int main(int argc,char** argv) {
    uint32_t storage[bytes/4]={};
    assert(!pack(storage));
    unsigned size=0;
    for (const auto& seq:sequences) {
        assert(seq.offset==size && seq.size%32==0);
        size+=seq.size;
    }
    assert(size==sequenceBytes);
    if (argc==1) return 0;
    std::ifstream archive(argv[1],std::ios::binary);
    uint8_t sequence[sequenceBytes]={};
    for (const auto& seq:sequences) {
        const unsigned start=seq.file==626 ? 0x731F80 : seq.file==627 ? 0x7383A0 : 0x73A560;
        archive.seekg(start);
        auto data=sequence+seq.offset;
        assert(archive.read(reinterpret_cast<char*>(data),seq.size));
        assert(hash(data,seq.size)==seq.hash);
    }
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
        if (i<40 || i==49) { assert(row[1]==~0u && !row[2]); continue; }
        const unsigned start=0x428+row[1];
        assert(start%32==0 && start<waveBytes && row[2]<=waveBytes-start);
        assert(storage[start/4]==0x56415743 && storage[start/4+3]==row[2]);
    }
    for (unsigned offset:{0u,0xA0u,0x1A0u,0x240u})
        assert(storage[(waveBytes+offset)/4]==0x4B4E4243);
}
