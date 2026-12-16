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
            assert(file.decode(key,loaded)==(mode==0));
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
    Inventory bag{};
    uint32_t shelves[180]={};
    Storage s{&bag,shelves};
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
