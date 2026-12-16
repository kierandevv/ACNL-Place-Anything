#include "layout.hpp"
#include <cassert>
using namespace outdoor;
int main() {
    uint8_t id[44]={1};
    assert(!residentKey(id));
    id[22]=1;
    const auto key=residentKey(id);
    id[22]=2;
    assert(key && key!=residentKey(id));
    Layout town{key,1,{}}, loaded{};
    town.pieces[1]={0x12342F28,65,68,2,14,179,112,0,0};
    LayoutFile file{};
    {
        Layout pair{key,1,{}};
        pair.pieces[0]={0x2A5E,65,68,2,14,179,112,0,91};
        pair.pieces[2]={0x2A5E,64,68,2,15,178,112,0,0};
        assert(!pair.moveSong(0,1,90) && !pair.moveSong(0,0,90));
        assert(!pair.moveSong(0,2,3) && !pair.moveSong(0,layoutSlots,90));
        pair.pieces[2].power=1;
        assert(!pair.moveSong(0,2,90));
        pair.pieces[2].power=0;
        assert(pair.moveSong(0,2,90) && !pair.moveSong(0,2,90));
        assert(pair.valid() && !pair.pieces[0].song && pair.pieces[2].song==91);
        pair.pieces[0]={};
        file.encode(pair);
        assert(file.decode(key,loaded) && sameLayout(pair,loaded));
    }
    // Round-trip every track after repeated source changes. The song bits
    // share bytes with pocket and rotation, including on the last record.
    for (unsigned song=0;song<songCount;++song) {
        Layout group{key,1,{}};
        for (unsigned i=0;i<layoutSlots;++i)
            group.pieces[i]={0x2A5E,uint8_t(40+i),40,uint8_t(i%4),
                             uint8_t(i%16),uint8_t(i),112,0,0};
        group.pieces[0].song=song+1;
        for (unsigned i=0;i<layoutSlots;++i) {
            const unsigned next=(i+1)%layoutSlots;
            assert(group.moveSong(i,next,song));
            assert(group.valid() && group.pieces[next].song==song+1);
            file.encode(group);
            assert(file.decode(key,loaded) && sameLayout(group,loaded));
        }
    }
    file.encode(town);
    assert(!file.decode(key+1,loaded));
    assert(file.decode(key,loaded));
    assert(loaded.pieces[1].item==0x12342F28 && loaded.pieces[1].height==112);
    for (unsigned mode=0;mode<=3;++mode) {
        for (unsigned turn=0;turn<4;++turn) {
            auto trial=town;
            trial.pieces[1].rotation=turn;
            trial.pieces[1].power=mode;
            file.encode(trial);
            assert(file.decode(key,loaded)==(mode<3));
            if (mode<3) {
                assert(loaded.pieces[1].rotation==turn);
                assert(loaded.pieces[1].power==mode);
            }
            file.put(0,0x01414C50);
            file.put(42,fingerprint(file.bytes,42));
            assert(!file.decode(key,loaded));
            assert(file.decode(key,loaded,priorSize)==(mode==0));
            file.put(0,0x02414C50);
            file.put(42,fingerprint(file.bytes,42));
            assert(file.decode(key,loaded,priorSize)==(mode<3));
            if (mode<3) assert(loaded.pieces[1].power==mode && !loaded.pieces[3].item);
        }
    }
    for (unsigned song=0;song<=255;++song) for (unsigned pocket=0;pocket<16;++pocket) {
        auto trial=town;
        trial.pieces[1].song=song;
        trial.pieces[1].pocket=pocket;
        file.encode(trial);
        assert(file.decode(key,loaded)==(song<=songCount));
        if (song<=songCount) {
            assert(loaded.pieces[1].song==song && loaded.pieces[1].pocket==pocket);
            assert(loaded.pieces[1].rotation==2 && loaded.pieces[1].power==0);
        }
    }
    auto conflict=town;
    conflict.pieces[1].song=1;
    conflict.pieces[2]={0x2A5E,70,68,0,9,178,112,0,2};
    assert(!conflict.valid());
    file.encode(town);
    assert(file.decode(key,loaded));
    for (auto& byte:file.bytes) {
        byte^=1;
        assert(!file.decode(key,loaded));
        byte^=1;
    }
    for (unsigned n=0;n<sizeof(file);++n) assert(!file.decode(key,loaded,n));
    Layout extended{key,3,{}};
    for (unsigned i=0;i<layoutSlots;++i)
        extended.pieces[i]={0x2A44,uint8_t(18+25*(i%3)),uint8_t(18+25*(i/9)+i%9),2,0,uint8_t(i),112,0,0};
    file.encode(extended);
    assert(file.decode(key,loaded));
    assert(sameLayout(loaded,extended));
    auto stale=loaded;
    stale.pieces[23].item|=0x10000;
    assert(!sameLayout(stale,extended));
    stale=loaded;
    stale.pieces[0].power=1;
    assert(!sameLayout(stale,extended));
    assert(loaded.pieces[23].shelf==23 && loaded.pieces[0].shelf==0);
    assert(roomFor(loaded,layoutSlots,18,18));
    assert(roomFor(loaded,0,18,18));
    assert(!roomFor(loaded,layoutSlots,37,18));
    assert(roomFor(loaded,0,37,18));
    assert(distance(18,18,loaded.pieces[1])==25);
    Inventory bag{};
    uint32_t shelves[180]={};
    Storage s{&bag,shelves};
    for (unsigned n=0;n<layoutSlots;++n) shelves[n]=extended.pieces[n].item;
    uint32_t dormant=0;
    bool changed=false;
    assert(nextRecord(extended,s,0,18,18,0,dormant,changed)==0 && !changed);
    assert(nextRecord(extended,s,1,18,18,0,dormant,changed)==3);
    assert(nextRecord(extended,s,0,18,18,9,dormant,changed)==6);
    dormant=1;
    assert(nextRecord(extended,s,0,18,18,72,dormant,changed)==layoutSlots);
    nextRecord(extended,s,0,29,18,0,dormant,changed);
    assert(dormant==1);
    nextRecord(extended,s,0,30,18,0,dormant,changed);
    assert(!dormant);
    assert(nextRecord(extended,s,0,26,18,0,dormant,changed)==0);
    assert(nextRecord(extended,s,0,27,18,0,dormant,changed)==layoutSlots);
    shelves[23]=emptyItem;
    nextRecord(extended,s,0,18,18,1u<<23,dormant,changed);
    assert(!changed && extended.pieces[23].item);
    nextRecord(extended,s,0,18,18,0,dormant,changed);
    assert(changed && !extended.pieces[23].item);
    Record& p=town.pieces[1];
    shelves[179]=0x2F28;
    assert(!backed(p,s));
    shelves[179]=p.item;
    assert(backed(p,s));
    town.pieces[2]=p;
    file.encode(town);
    assert(!file.decode(key,loaded));
    town.pieces[2]={};
    p.shelf=180;
    assert(!town.valid() && !backed(p,s));
    p.shelf=179;
    p.rotation=4;
    assert(!town.valid());
    p={};
    town.generation=2;
    file.encode(town);
    assert(file.decode(key,loaded) && loaded.generation==2 && !loaded.pieces[1].item);
}
