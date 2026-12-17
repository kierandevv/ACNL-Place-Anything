#include "layout.hpp"
#include <cassert>
#include <initializer_list>
using namespace outdoor;
int main() {
    uint8_t id[44]={1};
    assert(!residentKey(id));
    id[22]=1;
    const auto key=residentKey(id);
    id[22]=2;
    assert(key && key!=residentKey(id));
    Layout town{key,1,{}}, loaded{};
    town.pieces[1]={0x12342F28,65,68,2,14,179,112,0,0,0};
    LayoutFile file{};
    {
        Layout pair{key,1,{}};
        pair.pieces[0]={0x2A5E,65,68,2,14,179,112,0,91,0};
        pair.pieces[2]={0x2A5E,64,68,2,15,178,112,0,0,0};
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
                             uint8_t(i%16),uint8_t(i),112,0,0,0};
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
    conflict.pieces[2]={0x2A5E,70,68,0,9,178,112,0,2,0};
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
        extended.pieces[i]={0x2A44,uint8_t(18+25*(i%3)),uint8_t(18+25*(i/9)+i%9),2,0,uint8_t(i),112,0,0,0};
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
    assert(distance(18,18,loaded.pieces[1])==25);
    ActiveSet live{};
    assert(live.slot(layoutSlots)==-1);
    for (unsigned i=0;i<previewSlots;++i) live.add(i,layoutSlots-1-i,i%2);
    assert(live.occupied==0xFFFFFF && live.records==0xFFFFFF && live.visual==0xAAAAAA);
    unsigned count=0;
    for (auto bits=live.occupied;bits;) {
        unsigned i=ActiveSet::take(bits);
        assert(i==count++ && live.slot(layoutSlots-1-i)==int(i));
        live.remove(i,layoutSlots-1-i);
        assert(live.slot(layoutSlots-1-i)==-1);
    }
    assert(!live.occupied && !live.records && !live.visual);
    live.add(23,12,false);
    assert(live.slot(12)==23 && !live.visual);
    Inventory bag{};
    uint32_t shelves[180]={};
    Storage s{&bag,shelves};
    for (unsigned n=0;n<layoutSlots;++n) shelves[n]=extended.pieces[n].item;
    uint32_t dormant=0;
    bool changed=false;
    {
        // Stream a full cluster into reversed actor slots, then reuse
        // two slots in the opposite order. No duplicate restore requests.
        auto cluster=extended;
        ActiveSet active{};
        for (unsigned i=0;i<layoutSlots;++i) {
            cluster.pieces[i].x=38+i%6;
            cluster.pieces[i].z=25+2*(i/6);
        }
        file.encode(cluster);
        Layout reload{};
        assert(file.decode(key,reload) && sameLayout(cluster,reload));
        auto next=[&] {
            return nextRecord(reload,s,0,40,30,active.records,dormant,changed);
        };
        for (unsigned i=0;i<layoutSlots;++i) {
            assert(next()==i && !changed);
            active.add(23-i,i,i==1);
        }
        assert(next()==layoutSlots && active.visual==(1u<<22));
        active.remove(22,1);
        active.remove(0,23);
        assert(next()==1 && !active.visual);
        active.add(0,1,true);
        assert(next()==23);
        active.add(22,23,false);
        assert(next()==layoutSlots && active.visual==1);
        assert(active.slot(23)==22 && active.slot(1)==0);
    }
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
    {
        Layout stack{key,2,{}};
        stack.pieces[23]={0x29E4,65,68,2,11,1,112,0,0,0};
        stack.pieces[0]={0x2F28,65,68,2,12,2,112,2,0,24};
        stack.pieces[1]={0x2BA3,64,68,3,13,3,112,0,0,24};
        assert(stack.valid() && stack.carries(23));
        file.encode(stack);
        assert(file.bytes[3]==4 && file.decode(key,loaded) && sameLayout(stack,loaded));
        auto shape=[](const uint32_t* id)->unsigned {
            return *id==0x2D31 ? 1 : *id==0x2E71 ? 2 : 0;
        };
        assert(stack.topAt(23,65,68,shape)==0 && stack.topAt(23,64,68,shape)==1);
        stack.carry(23,{1,64,68,2,1,2},{1,65,68,2,1,3},shape);
        assert(stack.topAt(23,65,68,shape)==0 && stack.topAt(23,65,69,shape)==1);
        stack.carry(23,{1,65,68,2,1,3},{1,65,69,2,1,3},shape);
        assert(stack.topAt(23,65,69,shape)==0 && stack.topAt(23,65,70,shape)==1);
        stack.carry(23,{1,65,69,2,1,3},{1,64,68,2,1,2},shape);
        assert(sameLayout(stack,loaded));
        // Either half of a wide item should pick the same actor. Check
        // both turn directions, including the anchor swap on turn 2.
        for (int delta:{1,3}) {
            for (unsigned id:{0x2D31u,0x2E71u}) {
                Layout tops{key,3,{}};
                tops.pieces[4]={0x29F0,65,68,0,10,2,112,0,0,0};
                tops.pieces[1]={id,65,68,0,11,3,112,2,0,5};
                const auto before=tops;
                acnl_outdoor::Placement base{0x29F0,65,68,2,2,0};
                for (int k=0;k<4;++k) {
                    acnl_outdoor::Placement area{};
                    assert(tops.upperBounds(1,shape,area));
                    assert(tops.fitsOn(4,base,area,shape,1));
                    assert(!tops.fitsOn(4,base,area,shape));
                    assert(!tops.fitsOn(4,base,{1,66,69,2,1,0},shape,1));
                    for (int x=65;x<67;++x) for (int z=68;z<70;++z) {
                        assert(tops.topAt(4,x,z,shape)==(area.covers(x,z)?1:layoutSlots));
                        assert(tops.fitsOn(4,base,{1,uint16_t(x),uint16_t(z),1,1,0},shape)
                               ==!area.covers(x,z));
                    }
                    file.encode(tops);
                    Layout copy{};
                    assert(file.decode(key,copy) && sameLayout(tops,copy));
                    auto rotated=base;
                    rotated.quarterTurns=(base.quarterTurns+delta)%4;
                    tops.carry(4,base,rotated,shape);
                    base=rotated;
                }
                assert(sameLayout(tops,before));
            }
        }
        {
            Layout turns{key,3,{}};
            turns.pieces[0]={0x29F0,65,68,0,11,1,112,0,0,0};
            turns.pieces[1]={0x2D31,66,68,2,12,2,112,2,0,1};
            acnl_outdoor::Placement base{0x29F0,65,68,2,2,0},area{};
            auto& tv=turns.pieces[1];
            int ax,az;
            turns.pieces[2]={0x2BA3,66,69,0,13,3,112,0,0,1};
            assert(!turns.turnArea(1,base,66,68,3,shape,ax,az,area));
            assert(!turns.turnArea(1,base,65,69,3,shape,ax,az,area));
            assert(turns.turnArea(1,base,65,68,3,shape,ax,az,area));
            turns.pieces[2]={};
            const auto before=turns;
            for (int k=0;k<4;++k) {
                const uint8_t next=(tv.rotation+1)%4;
                assert(turns.turnArea(1,base,66,68,next,shape,ax,az,area));
                assert(area.covers(66,68));
                tv.x=ax;
                tv.z=az;
                tv.rotation=next;
            }
            assert(sameLayout(turns,before));
        }
        {
            const acnl_outdoor::Placement base{0x29F0,65,68,2,2,0};
            Layout slides{key,3,{}};
            slides.pieces[0]={0x29F0,65,68,0,11,1,112,0,0,0};
            auto& top=slides.pieces[1];
            top={0x2D31,66,68,2,12,2,112,2,0,1};
            assert(slides.slideTarget(0,base,65,68,0,1,false,shape)==1);
            assert(slides.slideTarget(0,base,66,68,0,1,false,shape)==1);
            assert(slides.slideTarget(0,base,65,68,-1,0,false,shape)==layoutSlots);
            slides.pieces[2]={0x2BA3,66,69,0,13,3,112,0,0,1};
            assert(slides.slideTarget(0,base,65,68,0,1,false,shape)==layoutSlots);
            slides.pieces[2]={};
            ++top.z;
            assert(slides.slideTarget(0,base,65,68,0,-1,true,shape)==1);
            assert(slides.slideTarget(0,base,65,69,0,1,false,shape)==layoutSlots);
            slides.pieces[2]={0x2BA3,65,68,0,13,3,112,0,0,1};
            assert(slides.slideTarget(0,base,65,68,0,-1,true,shape)==layoutSlots);
            assert(slides.slideTarget(0,base,66,68,0,-1,true,shape)==layoutSlots);
            slides.pieces[2]={};
            top={0x2E71,65,68,0,12,2,112,0,0,1};
            assert(slides.slideTarget(0,base,65,68,0,1,false,shape)==layoutSlots);
            top.item=0x2BA3;
            assert(slides.slideTarget(0,base,65,68,1,0,false,shape)==1);
            assert(slides.slideTarget(0,base,65,68,1,1,false,shape)==layoutSlots);
        }
        stack=loaded;
        stack.pieces[0].support=2;
        assert(!stack.valid());
        stack=loaded;
        stack.pieces[1].x=65;
        assert(!stack.valid());
        stack=loaded;
        for (const auto& piece:stack.pieces) if (piece.item) shelves[piece.shelf]=piece.item;
        dormant=0;
        assert(nextRecord(stack,s,0,65,68,0,dormant,changed)==23);
        assert(nextRecord(stack,s,0,65,68,1u<<23,dormant,changed)==0);
        shelves[1]=emptyItem;
        assert(nextRecord(stack,s,0,65,68,0,dormant,changed)==layoutSlots);
        assert(changed && !stack.carries(23) && !stack.pieces[0].item && shelves[2]==0x2F28);
    }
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
