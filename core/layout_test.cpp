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
    town.pieces[1]={0x12342F28,65,68,2,14,179,112};
    LayoutFile file{};
    file.encode(town);
    assert(!file.decode(key+1,loaded));
    assert(file.decode(key,loaded));
    assert(loaded.pieces[1].item==0x12342F28 && loaded.pieces[1].height==112);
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
