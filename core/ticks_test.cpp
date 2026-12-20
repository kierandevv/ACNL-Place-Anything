#include "module.hpp"
#include <cassert>
#include <cstdlib>
#include <fstream>
#include <cstring>
#include <vector>

using namespace outdoor::effectsData;

int main(int argc,char** argv) {
    unsigned slideCount=0;
    for (unsigned item=0x29DF;item<=0x30CB;++item) slideCount+=bigSlide(item);
    assert(slideCount==13 && bigSlide(0x3037) && bigSlide(0x3040));
    assert(!bigSlide(0x3030) && !bigSlide(0x3034) && !bigSlide(0x303C));
    assert(instrumentSize(bigSlideBank)==19520);
    uint32_t storage[bytes/4]={};
    assert(!pack(storage));
    unsigned size=0;
    for (const auto& seq:sequences) {
        assert(seq.offset==size && seq.size%32==0);
        size+=seq.size;
    }
    assert(size==selectorCommands.offset && size+selectorCommands.size==sequenceBytes);
    if (argc==1) return 0;
    // tools/check.py supplies the house-only banks found in shared
    // and selector sequences. Each must have exactly one loading path.
    for (int arg=2;arg<argc;++arg) {
        const unsigned file=std::strtoul(argv[arg],nullptr,10);
        unsigned owners=0;
        for (auto bank:banks) owners+=bank.file==file;
        for (auto bank:instruments) owners+=bank.file==file;
        assert(owners==1);
    }
    std::ifstream archive(argv[1],std::ios::binary);
    uint8_t sequence[sequenceBytes]={};
    for (const auto& seq:sequences) {
        const unsigned start=seq.file==626 ? 0x731F80 : seq.file==627 ? 0x7383A0 : 0x73A560;
        archive.seekg(start);
        auto data=sequence+seq.offset;
        assert(archive.read(reinterpret_cast<char*>(data),seq.size));
        assert(hash(data,seq.size)==seq.hash);
    }
    assert(selectorCommands.offset==sequences[2].offset+sequences[2].size);
    archive.seekg(0x68E0E0);
    auto menu=sequence+selectorCommands.offset;
    assert(archive.read(reinterpret_cast<char*>(menu),selectorCommands.size));
    assert(hash(menu,selectorCommands.size)==selectorCommands.hash);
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
    assert(storage[3]==waveBytes && storage[0x48/4]==62);
    for (unsigned i=0;i<62;++i) {
        const auto row=storage+0x4C/4+i*3;
        if (i>=19 && i<40) { assert(row[1]==~0u && !row[2]); continue; }
        const unsigned start=0x428+row[1];
        assert(start%32==0 && start<waveBytes && row[2]<=waveBytes-start);
        std::vector<char> wave(row[2]);
        archive.seekg(0x68D420+(i<19 ? 0x1B20+start-0x2C200 : 0x363E0+start-0x440));
        assert(archive.read(wave.data(),wave.size()));
        assert(!std::memcmp(wave.data(),reinterpret_cast<char*>(storage)+start,wave.size()));
        assert(storage[start/4]==0x56415743 && storage[start/4+3]==row[2]);
    }
    for (auto bank:banks)
        assert(storage[(waveBytes+bank.offset)/4]==0x4B4E4243);

    unsigned allocated=0;
    for (unsigned i=0;i<instrumentCount;++i) {
        const auto& spec=instruments[i];
        const auto waves=spec.waveSize;
        std::vector<uint32_t> words(instrumentSize(i)/4);
        auto buffer=reinterpret_cast<char*>(words.data());
        auto block=reinterpret_cast<uint8_t*>(buffer);
        allocated+=instrumentSize(i);
        archive.seekg(0x68D420+spec.waves);
        assert(archive.read(buffer,waves));
        archive.seekg(0x68D420+spec.bank);
        assert(archive.read(buffer+waves,spec.bankSize));
        assert(instrumentDataValid(i,block));
        for (unsigned off:{0u,waves,instrumentSize(i)-1}) {
            block[off]^=1;
            assert(!instrumentDataValid(i,block));
            block[off]^=1;
        }
        const auto bank=words.data()+waves/4;
        assert(bank[0]==0x4B4E4243 && bank[3]<=spec.bankSize);
        const auto table=bank+(40+bank[11])/4;
        assert(table[0]==spec.count);
        const uint32_t location=i%2 ? 0xfff00000 : 0x100000;
        bindInstrument(storage,i,location);
        for (unsigned j=0;j<spec.count;++j) {
            assert(table[1+2*j]==0x05000005 && table[2+2*j]==spec.first+j);
            const auto row=storage+0x4C/4+(spec.first+j)*3;
            const auto offset=0x428u+row[1]-location;
            assert(offset%32==0 && offset+row[2]<=waves);
            auto wave=words.data()+offset/4;
            assert(wave[0]==0x56415743 && wave[3]==row[2]);
        }
    }
    assert(storage[0x48/4]==78 && allocated==0x3A5E0+0xFC0+19520);
    for (auto bank:banks)
        if (bank.file>=1616 && bank.file<=1618)
            assert(storage[(waveBytes+bank.offset+0x9C)/4]==54+bank.file-1616);
    std::vector<uint32_t> songs(boxBytes/4);
    archive.seekg(0x68D420+boxOffset);
    assert(archive.read(reinterpret_cast<char*>(songs.data()),boxBytes));
    assert(boxDataValid(songs.data()));
    for (unsigned i : {0u,boxBytes/8,boxBytes/4-1}) {
        songs[i]^=1;
        assert(!boxDataValid(songs.data()));
        songs[i]^=1;
    }
    std::vector<uint32_t> original(extensionBytes/4);
    archive.seekg(0x76A060);
    assert(archive.read(reinterpret_cast<char*>(original.data()),extensionBytes));
    auto raw=reinterpret_cast<uint8_t*>(original.data());
    assert(extensionValid(raw,raw+prefix));
    for (auto offset:{0u,prefix, prefix+trackBytes-1}) {
        raw[offset]^=1;
        assert(!extensionValid(raw,raw+prefix));
        raw[offset]^=1;
    }
    auto packed=original;
    auto data=reinterpret_cast<uint8_t*>(packed.data());
    std::memmove(data+prefix,raw+prefix+trackBytes,packedBytes-prefix);
    compact(packed.data());
    assert(packed[3]==packedBytes && packed[12]+packed[13]==packedBytes);
    assert(packed[10]==packed[0x1B84/4] && packed[9]+packed[10]==packed[12]);
    assert(!std::memcmp(data+packed[12],raw+original[12],packed[13]));
    for (unsigned i=0;i<289;++i) {
        auto before=entry(original.data(),i),after=entry(packed.data(),i);
        assert(before[0]==after[0] && before[1]==after[1] && before[3]==after[3]);
        const auto start=0x1B88+before[2];
        if (i && i<=trackCount) {
            assert(after[2]==~0u && before[0]==672+i);
            assert(start>=prefix && start+before[3]<=prefix+trackBytes);
            assert(start-prefix==before[2]-0x538);
        } else {
            const auto dest=0x1B88+after[2];
            assert(dest+after[3]<=packed[12]);
            assert(!std::memcmp(data+dest,raw+start,before[3]));
        }
    }
}
