#include "layout.hpp"
#include <cassert>
#include <initializer_list>
using namespace outdoor;
int main() {
    assert(adjacentStep(-32,63.99f) && adjacentStep(63.99f,-32));
    assert(!adjacentStep(-32.01f,0) && !adjacentStep(0,-32.01f));
    assert(!adjacentStep(64,0) && !adjacentStep(0,64));
    {
        RecordSet retained{};
        assert(!retained.exceeds(0));
        for (unsigned i=0;i<32;++i) retained.set(i*5);
        assert(retained.exceeds(31) && !retained.exceeds(32));
        retained.set(179);
        assert(retained.exceeds(32));
        retained.clear(0);
        assert(!retained.exceeds(32));
    }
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
        Layout boxes=town;
        for (unsigned i=0;i<songCount;++i) {
            boxes.pieces[1].item=firstBox+i;
            assert(boxes.valid());
            file.encode(boxes,2);
            assert(file.decode(key,loaded) && loaded.pieces[1].item==firstBox+i);
        }
        for (unsigned id : {0x21E3u,0x223Fu,0x212Bu}) {
            boxes.pieces[1].item=id;
            assert(!boxes.valid());
        }
        boxes.pieces[1].item=firstBox;
        boxes.pieces[1].power=2;
        assert(!boxes.valid());
        boxes.pieces[1].power=0;
        boxes.pieces[1].song=1;
        assert(!boxes.valid());
    }
    {
        PendingLayout pending{};
        const SaveStamp target{11,22};
        pending.encode(town,target);
        assert(!pending.decode(key,{},loaded));
        assert(!pending.decode(key,{11,23},loaded));
        assert(!pending.decode(key+1,target,loaded));
        for (unsigned i=0;i<sizeof(pending);++i) {
            auto& byte=reinterpret_cast<uint8_t*>(&pending)[i];
            byte^=1;
            assert(!pending.decode(key,target,loaded));
            byte^=1;
        }
        assert(pending.decode(key,target,loaded) && loaded.generation==town.generation+1);
        loaded.generation=town.generation;
        assert(sameLayout(loaded,town));
        loaded={};
    }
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
            group.pieces[i]={0x2A5E,uint8_t(20+i%60),uint8_t(40+i/60),uint8_t(i%4),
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
    for (unsigned i=0;i<oldSlots;++i)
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
    constexpr auto mask=~0u>>(32-previewSlots);
    assert(live.occupied==mask && live.records.has(179) &&
           live.records.has(layoutSlots-previewSlots) && !live.records.has(layoutSlots-previewSlots-1) &&
           live.visual==(mask&0xAAAAAAAAu));
    unsigned count=0;
    for (auto bits=live.occupied;bits;) {
        unsigned i=ActiveSet::take(bits);
        assert(i==count++ && live.slot(layoutSlots-1-i)==int(i));
        live.remove(i,layoutSlots-1-i);
        assert(live.slot(layoutSlots-1-i)==-1);
    }
    assert(!live.occupied && !live.records.has(179) && !live.visual);
    live.add(23,12,false);
    assert(live.slot(12)==23 && !live.visual);
#ifdef OUTDOOR_HARDWARE32
    {
        Layout cluster{key,42,{}};
        ActiveSet active{};
        Stream stream{};
        for (unsigned i=0;i<32;++i) {
            cluster.pieces[i]={0x2D42,uint8_t(40+i%8),uint8_t(30+i/8),0,0,uint8_t(i),112,0,0,0};
            active.add(i,i,false);
        }
        assert(!cluster.singleGroupWithTops());
        cluster.pieces[179]=cluster.pieces[31];
        assert(!cluster.streamedTops());
        cluster.pieces[179]={};
        cluster.pieces[0].item=cluster.pieces[3].item=0x29F0;
        cluster.pieces[1].support=cluster.pieces[2].support=1;
        cluster.pieces[4].support=4;
        assert(cluster.singleGroupWithTops());
        assert(!cluster.streamedTops());
        cluster.pieces[179]=cluster.pieces[31];
        assert(cluster.streamedTops());
        assert(!cluster.singleGroupWithTops());
        cluster.pieces[31]={};
        assert(cluster.singleGroupWithTops());
        cluster.pieces[179]={};
        assert(!cluster.singleGroupWithTops());
        cluster.pieces[31]={0x2D42,47,33,0,0,31,112,0,0,0};
        active.remove(1,1);
        active.remove(2,2);
        stream.refresh(cluster,42,32,42,32,true);
        assert(stream.lastTop==4 && stream.next(cluster,active,true)==2);
        assert(stream.next(cluster,active,false)==1);
        stream.deferred.set(2);
        assert(stream.next(cluster,active,true)==1);
        stream.deferred.clear(2);
        active.remove(31,31);
        assert(stream.next(cluster,active,true)==1);
        active.add(31,31,false);
        active.add(1,1,false);
        active.add(2,2,false);
        stream.rememberFit(2,active);
        active.remove(1,1);
        active.remove(2,2);
        stream.refresh(cluster,43,32,43,32,true);
        assert(stream.repeatFit && stream.next(cluster,active,true)==1);
        stream.invalidate();
        stream.refresh(cluster,42,32,42,32,false);
        assert(stream.next(cluster,active,true)==1);
    }
    {
        Layout cluster{key,42,{}};
        ActiveSet active{};
        Stream stream{};
        for (unsigned i=0;i<32;++i) {
            cluster.pieces[i]={0x2D42,uint8_t(40+i%8),uint8_t(30+i/8),0,0,uint8_t(i),112,0,0,0};
            active.add(i,i,false);
        }
        cluster.pieces[0].item=0x29F0;
        cluster.pieces[1]={0x2A28,41,30,0,0,1,112,1,0,1};
        stream.rememberFit(1,active);
        active.remove(1,1);
        active.remove(31,31);
        stream.refresh(cluster,42,32,42,32);
        assert(stream.next(cluster,active,true)==31);
        assert(stream.next(cluster,active,false)==1);
        active.add(31,31,false);
        assert(stream.next(cluster,active,true)==1);
        active.remove(31,31);
        cluster.pieces[100]={0x2D42,50,30,0,0,100,112,0,0,0};
        stream.refresh(cluster,43,32,43,32);
        assert(stream.next(cluster,active,true)==1);
        cluster.pieces[100]={};
        stream.invalidate();
        stream.refresh(cluster,42,32,42,32);
        assert(stream.next(cluster,active,true)==1);
        // Only a full single-pool cluster may bring the outer floor
        // into the batch. The attachment must not block a lone request.
        cluster.pieces[31].x=55;
        stream.invalidate();
        stream.refresh(cluster,42,32,42,32,true);
        assert(stream.nearby.has(31) && stream.next(cluster,active,false)==31);
        stream.deferred.set(31);
        assert(stream.next(cluster,active,true)==1);
        stream.invalidate();
        stream.refresh(cluster,42,32,42,32);
        assert(!stream.nearby.has(31));
        stream.invalidate();
        stream.refresh(cluster,41,32,41,32,true);
        assert(!stream.nearby.has(31) && stream.next(cluster,active,true)==1);
        cluster.pieces[100]={0x2D42,43,31,0,0,100,112,0,0,0};
        stream.refresh(cluster,42,32,42,32,true);
        assert(!stream.nearby.has(31) && stream.next(cluster,active,true)==1);
        cluster.pieces[100]={};
        cluster.pieces[30].x=54;
        cluster.pieces[29].support=31;
        stream.invalidate();
        stream.refresh(cluster,42,32,42,32,true);
        assert(!stream.nearby.has(31) && !stream.nearby.has(29));
    }
#endif
    {
        Layout patch{key,0,{}};
        ActiveSet active{};
        Stream stream{};
        patch.pieces[0]={0x2F28,41,40,0,0,0,112,0,0,0};
        patch.pieces[1]={0x2D42,42,40,0,0,1,112,0,0,0};
        patch.pieces[2]={0x2C7B,46,40,0,0,2,112,0,0,0};
        patch.pieces[3]={0x2A28,47,40,0,0,3,112,0,0,0};
        patch.pieces[4]={0x2C7B,44,40,0,0,4,112,0,0,0};
        patch.pieces[5]={0x2A28,42,40,0,0,5,112,0,0,2};
        stream.refresh(patch,40,40,40,40);
        assert(stream.next(patch,active)==0);
        active.add(0,0,false);
        assert(stream.next(patch,active)==1);
        assert(stream.next(patch,active,true)==4);
        active.add(1,4,false);
        assert(stream.next(patch,active,true)==2);
        stream.deferred.set(2);
        assert(stream.next(patch,active,true)==1);
        active.add(2,1,false);
        assert(stream.next(patch,active,true)==5);
        active.add(3,5,false);
        assert(stream.next(patch,active,true)==3);
        // A blocked panel must not admit its child, and must be
        // reconsidered without a camera move when the pass ends.
        active.remove(2,1);
        active.remove(3,5);
        active.add(4,3,false);
        active.add(5,2,false);
        for (unsigned attempt=0;attempt<10;++attempt) {
            assert(stream.next(patch,active,true)==1);
            stream.deferred.set(1);
            assert(stream.next(patch,active,true)==layoutSlots);
        }
        active.add(2,1,false);
        assert(stream.next(patch,active,true)==5);
    }
    Inventory bag{};
    uint32_t shelves[180]={};
    Storage s{&bag,shelves};
    for (unsigned n=0;n<layoutSlots;++n) shelves[n]=extended.pieces[n].item;
    {
        Layout players{key,1,{}};
        players.pieces[2]={0x29F0,40,29,0,12,2,112,0,0,0};
        players.pieces[8]={0x2C4C,40,30,0,12,8,112,0,1,3};
        players.pieces[4]={0x2A5E,43,25,0,12,4,112,0,0,0};
        uint32_t slots[180]={};
        Storage inv{&bag,slots};
        for (unsigned i:{2,4,8}) slots[i]=players.pieces[i].item;
        assert(supportBacked(players,8,inv));
        for (auto replacement:{emptyItem,0x129F0u}) {
            slots[2]=replacement;
            assert(backed(players.pieces[8],inv) && !supportBacked(players,8,inv));
            assert(supportBacked(players,4,inv));
        }
        assert(players.moveSong(8,4,0));
        players.detach(2);
        assert(players.valid() && !players.pieces[8].item && players.pieces[4].song==1);
        assert(slots[8]==0x2C4C);
    }
    {
        // A table and its children must wait together. Moving a quarter
        // unit within the same tile reaches exact contact and wakes the base.
        Layout tables{key,42,{}};
        tables.pieces[0]={0x29F0,40,25,0,0,0,112,0,0,0};
        tables.pieces[4]={0x29E6,40,26,0,0,4,112,1,0,1};
        tables.pieces[5]={0x2C17,41,26,0,0,5,112,2,0,1};
        for (bool group:{false,true}) {
            Stream stream{};
            ActiveSet active{};
            stream.refresh(tables,40,27,40,27);
            assert(stream.next(tables,active,group)==0);
            stream.waitForPlayer(0,{0x29F0,40,25,2,2,0});
            stream.deferred.set(0);
            assert(!stream.playerMoved({1296,878.75f}));
            assert(stream.next(tables,active,group)==layoutSlots);
            assert(stream.playerMoved({1296,879}));
            assert(stream.next(tables,active,group)==0);
            active.add(9,0,false);
            assert(stream.next(tables,active,group)==4);
            active.add(10,4,false);
            assert(stream.next(tables,active,group)==5);
        }
    }
    {
        // NPC checks rotate through four blocked footprints. A fifth
        // record stays eligible for the normal poll.
        Layout town{key,1,{}};
        Stream stream{};
        const unsigned ids[]={0,31,32,layoutSlots-1,33};
        for (unsigned i=0;i<5;++i)
            town.pieces[ids[i]]={0x2A28,uint8_t(39+i),29,0,0,uint8_t(i),112,0,0,0};
        stream.refresh(town,40,30,40,30);
        for (auto n:ids) {
            const auto& p=town.pieces[n];
            stream.waitForVisitor(n,{p.item,p.x,p.z,1,2,1});
            stream.waitForVisitor(n,{p.item,p.x,p.z,1,2,1});
            stream.deferred.set(n);
        }
        assert(stream.visitorCount==4 && stream.nearby.has(33));
        unsigned calls=0;
        auto clear=[&](const acnl_outdoor::Placement& area) {
            assert(area.width==2 && area.height==1 && area.y==29);
            return ++calls>3;
        };
        for (unsigned t=1;t<=15;++t) {
            const bool woke=stream.visitorMoved(clear);
            assert(calls==(t<12 ? t/3 : t-8) && woke==(t>=12));
        }
        assert(!stream.visitorCount);
        for (unsigned i=0;i<4;++i)
            assert(stream.nearby.has(ids[i]) && !stream.deferred.has(ids[i]));
        stream.waitForVisitor(0,{1,39,29,1,1,0});
        stream.invalidate();
        for (unsigned i=0;i<4;++i) assert(!stream.visitorMoved(clear));
        stream.refresh(town,40,30,40,30);
        assert(!stream.visitorCount && stream.nearby.has(0) && calls==7);
    }
    {
        // Keep polling nearby obstacles as the player crosses tiles.
        // Do not wake a faraway record or lose the remaining queue entry.
        Layout town{key,1,{}};
        town.pieces[0]={0x2A28,31,29,0,0,0,112,0,0,0};
        town.pieces[32]={0x2A28,41,29,0,0,1,112,0,0,0};
        Stream stream{};
        stream.refresh(town,40,29,40,29);
        assert(!stream.singleBlockedTile());
        stream.waitForVisitor(0,{1,31,29,1,1,0});
        assert(stream.singleBlockedTile());
        stream.waitForVisitor(32,{1,41,29,1,1,0});
        assert(!stream.singleBlockedTile());
        unsigned calls=0;
        auto visit=[&](const acnl_outdoor::Placement& area) {
            ++calls;
            return area.x==41;
        };
        for (unsigned i=0;i<3;++i) assert(!stream.visitorMoved(visit));
        assert(calls==1 && stream.visitorIndex==1);
        stream.refresh(town,41,29,41,29);
        assert(stream.visitorCount==2 && !stream.nearby.has(0) && !stream.nearby.has(32));
        assert(!stream.visitorMoved(visit));
        stream.refresh(town,44,29,44,29);
        assert(stream.singleBlockedTile() && !stream.visitorIndex);
        assert(!stream.visitorMoved(visit));
        assert(stream.visitorMoved(visit) && calls==2);
        assert(!stream.nearby.has(0) && stream.nearby.has(32));
        assert(!stream.singleBlockedTile());
        stream.waitForVisitor(32,{1,41,29,2,2,0});
        assert(!stream.singleBlockedTile());
        stream.refresh(town,40,29,40,29);
        assert(stream.nearby.has(0));
    }
    {
        // Four floor records at a shared corner. Moving 15 units east
        // releases only the west pair, even without crossing a tile.
        Layout town{key,1,{}};
        Stream stream{};
        const unsigned ids[]={0,31,32,layoutSlots-1};
        for (unsigned i=0;i<4;++i)
            town.pieces[ids[i]]={0x2A28,uint8_t(39+i%2),uint8_t(29+i/2),0,0,uint8_t(i),112,0,0,0};
        stream.refresh(town,40,30,40,30);
        for (auto n:ids) {
            const auto& p=town.pieces[n];
            stream.waitForPlayer(n,{p.item,p.x,p.z,1,1,0});
            stream.waitForPlayer(n,{p.item,p.x,p.z,1,1,0});
            stream.deferred.set(n);
        }
        assert(stream.edgeCount==4 && !stream.nearby.any());
        assert(!stream.playerMoved({1294,960}));
        assert(stream.playerMoved({1295,960}) && stream.edgeCount==2);
        for (unsigned i=0;i<4;++i) {
            assert(stream.nearby.has(ids[i])==(i%2==0));
            assert(stream.deferred.has(ids[i])==(i%2!=0));
        }
        assert(!stream.playerMoved({1295,960}));
        assert(stream.playerMoved({1327,960}) && !stream.edgeCount);
        stream.waitForPlayer(0,{1,39,29,2,1,1});
        assert(!stream.playerMoved({1266,1006}));
        assert(stream.playerMoved({1265,1007}));
        stream.waitForPlayer(0,{1,39,29,2,1,1});
        stream.invalidate();
        stream.refresh(town,40,30,40,30);
        assert(!stream.edgeCount && stream.nearby.has(0));
    }
    {
        GroundRemoval removal{};
        RecordSet dormant{};
        uint8_t data[]={41,30,0,0,40,29,0,1};
        assert(!removal.finished(61,data,dormant) && !removal.x);
        dormant.set(layoutSlots-1);
        for (unsigned action:{61,64,82,93}) {
            assert(!removal.finished(action,data,dormant));
            const bool fill=action==82 || action==93;
            assert(removal.x==(fill?41:40) && removal.z==(fill?30:29));
            assert(removal.finished(6,data,dormant));
            removal={};
        }
        data[7]=2; // ordinary full pockets
        assert(!removal.finished(61,data,dormant) && !removal.x);
        data[7]=1;
        data[6]=1; // upper layer
        assert(!removal.finished(61,data,dormant) && !removal.x);
        for (uint8_t type:{3,4,5}) {
            data[6]=type;
            for (unsigned action:{65,66,62}) assert(!removal.finished(action,data,dormant));
            assert(removal.finished(6,data,dormant)==(type==3));
            assert(!removal.finished(63,data,dormant) && !removal.x);
        }
        data[4]=255;
        assert(!removal.finished(64,data,dormant) && !removal.x);
        assert(!removal.finished(83,data,dormant) && !removal.x); // burial
    }
    // Retry only the exact dormant floor footprint after ground pickup,
    // including rotated anchors and the last partial record word.
    {
        Layout blocked{key,1,{}};
        auto& floor=blocked.pieces[layoutSlots-1];
        blocked.pieces[0]={0x2BA3,40,30,0,0,1,112,0,0,uint8_t(layoutSlots)};
        blocked.pieces[32]={0x2A28,44,30,0,0,2,112,0,0,0};
        const auto kind=[](const uint32_t* item)->unsigned { return *item-0x29F0; };
        for (unsigned shape=0;shape<=4;++shape) for (uint8_t turn=0;turn<4;++turn) {
            floor={0x29F0u+shape,40,30,turn,0,0,112,0,0,0};
            acnl_outdoor::Placement area{};
            assert(footprint(floor.item,shape,40,30,turn,-1,-1,area));
            Stream stream{};
            stream.refresh(blocked,40,30,40,30);
            stream.dormant.set(0);
            stream.dormant.set(32);
            for (int x=37;x<=43;++x) for (int z=27;z<=33;++z) {
                stream.dormant.set(layoutSlots-1);
                stream.deferred.set(layoutSlots-1);
                const bool hit=area.covers(x,z);
                assert(stream.retryGround(blocked,x,z,kind)==hit);
                assert(stream.dormant.has(layoutSlots-1)!=hit);
                assert(stream.deferred.has(layoutSlots-1)!=hit);
                assert(stream.dormant.has(0) && stream.dormant.has(32));
            }
            stream.dormant.set(layoutSlots-1);
            stream.nearby.clear(layoutSlots-1);
            assert(!stream.retryGround(blocked,40,30,kind));
            assert(!stream.retryGround(blocked,96,30,kind));
        }
    }
    // At most one ground read per poll. Skip attachments and test the
    // end of a rotated footprint before wrapping back to the first slot.
    {
        acnl_outdoor::Registry<32> grid{};
        acnl_outdoor::Map map{96,80,[](void*,uint16_t,uint16_t){return true;},nullptr};
        size_t slot;
        assert(grid.place({1,40,30,1,1,0},map,slot)==acnl_outdoor::Result::ok && !slot);
        assert(grid.place({2,44,31,3,2,1},map,slot,0x7fffffff)==acnl_outdoor::Result::ok && slot==31);
        LiveGround scan{};
        unsigned calls=0;
        auto poll=[&](bool blocked) {
            unsigned before=calls;
            int hit=scan.check(grid,0x80000001u,[&](unsigned x,unsigned z) {
                ++calls;
                return blocked && x==45 && z==33;
            });
            assert(calls==before+1);
            return hit;
        };
        for (int i=0;i<13;++i) assert(poll(true)==-1);
        assert(scan.hits==7 && poll(false)==-1 && scan.hits==0);
        for (int i=0;i<13;++i) assert(poll(true)==-1);
        assert(poll(true)==31 && scan.slot==0);
        assert(scan.check(grid,0,[](unsigned,unsigned){assert(false);return false;})==-1);
    }
    // External changes need two clear observations separated by normal
    // play. A cancelled pocket prompt can make the ground look empty.
    {
        Layout saved{key,1,{}};
        Stream stream{};
        const auto kind=[](const uint32_t*)->unsigned { return 2; };
        unsigned checks=0;
        auto poll=[&](unsigned action,bool empty) {
            const unsigned before=checks;
            stream.groundTick(action);
            stream.pollGround(saved,kind,[&](const acnl_outdoor::Placement& area) {
                ++checks;
                assert(area.width==2 && area.height==2);
                return empty;
            });
            assert(checks-before<=1);
        };
        auto wait=[&](bool empty) {
            const unsigned before=checks;
            for (int i=0;i<40 && checks==before;++i) poll(6,empty);
            assert(checks==before+1);
        };
        for (unsigned n:{0u,32u,layoutSlots-1}) {
            saved.pieces[n]={0x29F0,40,30,0,0,uint8_t(n),112,0,0,0};
            stream.dormant.set(n);
            stream.watchGround(n);
        }
        stream.refresh(saved,40,30,40,30);
        wait(true);
        assert(stream.observedClear.has(0));
        for (int i=0;i<200;++i) poll(61,true);
        assert(!stream.observedClear.any() && checks==1);
        wait(false);
        wait(true);
        assert(stream.observedClear.has(layoutSlots-1));
        wait(false);
        wait(true);
        wait(true);
        assert(!stream.dormant.has(layoutSlots-1) && stream.dormant.has(32));
        wait(false);
        wait(false);
        assert(!stream.observedClear.any());
        stream.refresh(saved,80,60,80,60);
        assert(!stream.groundDelay && !stream.blockedGround.any());
        unsigned before=checks;
        for (int i=0;i<200;++i) poll(13,true);
        assert(checks==before);
    }
    // The old compact file has 24 entries and a checksum at offset 252.
    file.put(0,0x03414C50);
    file.put(oldSize-4,fingerprint(file.bytes,oldSize-4));
    assert(file.decode(key,loaded,oldSize) && sameLayout(extended,loaded));
    assert(!file.decode(key,loaded));
    {
        Layout cluster{key,17,{}};
        ActiveSet active{};
        Stream stream{};
        for (unsigned i=0;i<layoutSlots;++i) {
            cluster.pieces[i]={0x2D42,uint8_t(20+i%60),uint8_t(20+i/60),0,0,uint8_t(i),112,0,0,0};
            shelves[i]=0x2D42;
        }
        file.encode(cluster);
        assert(file.bytes[3]==5 && file.decode(key,loaded) && sameLayout(loaded,cluster));
        stream.refresh(cluster,79,22,79,22);
        assert(stream.next(cluster,active)==179);
        stream.deferred.set(179);
        assert(stream.next(cluster,active)!=179);
        stream.deferred={};
        for (unsigned i=0;i<previewSlots;++i) {
            unsigned n=stream.next(cluster,active);
            assert(n<layoutSlots && !active.records.has(n));
            active.add(previewSlots-1-i,n,i==1);
        }
        assert(active.slot(179)==int(previewSlots-1) && active.visual==(1u<<(previewSlots-2)));
        assert(stream.allRetained(active));
        stream.refresh(cluster,20,20,20,20);
        assert(!stream.allRetained(active));
        stream.refresh(cluster,79,22,79,22);
        active.remove(previewSlots-1,179);
        assert(stream.next(cluster,active)==179);
        active.add(previewSlots-1,179,false);
        shelves[179]=emptyItem;
        assert(!stream.reconcile(cluster,s,active,layoutSlots));
        active.remove(previewSlots-1,179);
        assert(stream.reconcile(cluster,s,active,layoutSlots));
        assert(!cluster.pieces[179].item);
        stream.refresh(cluster,20,20,20,20);
        assert(stream.next(cluster,active)==0);
        // Compare the masks to the original full scan across all word
        // boundaries, camera offsets, deferred candidates and removals.
        for (int x=16;x<96;++x) {
            stream.refresh(cluster,x,22,x+3,23);
            stream.deferred.set((x*11)%layoutSlots);
            stream.dormant.set((x*7)%layoutSlots);
            unsigned expected=layoutSlots,score=~0u;
            bool keep=true;
            for (unsigned n=0;n<layoutSlots;++n) {
                const auto& r=cluster.pieces[n];
                if (!r.item) continue;
                if (active.records.has(n)) {
                    if(stream.view.range(r)>keepRadius) keep=false;
                    continue;
                }
                if (!stream.view.near(r) || stream.dormant.has(n) || stream.deferred.has(n)) continue;
                if (stream.view.rank(r)<score) { expected=n; score=stream.view.rank(r); }
            }
            assert(stream.allRetained(active)==keep);
            assert(stream.next(cluster,active)==expected);
        }
        stream.refresh(cluster,20,20,20,20);
        stream.dormant.set(0);
        stream.refresh(cluster,33,20,33,20);
        assert(stream.dormant.has(0));
        stream.refresh(cluster,34,20,34,20);
        assert(!stream.dormant.has(0));
        // Predict the next tile only on a short move. Ignore stale camera on warp.
        View view{};
        view.update(30,20,30,20);
        assert(!view.near(cluster.pieces[22]));
        view.update(31,20,31,20);
        assert(view.near(cluster.pieces[22]));
        assert(view.rank(cluster.pieces[12])<view.rank(cluster.pieces[10]));
        view.update(65,20,30,20);
        assert(view.cx==65 && !view.dx);
        Record distant{};
        distant.z=20-keepRadius;
        assert(!view.refillAfterJump(distant,30,32));
        --distant.z;
        assert(!view.refillAfterJump(distant,32,32));
        assert(!view.refillAfterJump(distant,31,32));
        assert(view.refillAfterJump(distant,30,32));
        distant.z=20+keepRadius;
        assert(!view.refillAfterJump(distant,31,32));
        ++distant.z;
        assert(view.refillAfterJump(distant,31,32));
        assert(!view.refillAfterJump(distant,33,32));
        View moving=view;
        moving.update(65,21,65,21);
        assert(!moving.refillAfterJump(distant,30,32));
        moving.update(66,21,66,21);
        assert(!moving.refillAfterJump(distant,30,32));
        view.update(65,20,62,20);
        assert(view.range(cluster.pieces[42])==0);
        assert(view.replace(cluster.pieces[60],cluster.pieces[45]));
        assert(!view.replace(cluster.pieces[39],cluster.pieces[45]));
        assert(view.replace(cluster.pieces[38],cluster.pieces[45]));
        assert(!view.replace(cluster.pieces[38],cluster.pieces[39]));
        for (int sign : {-1,1}) {
            View lag{};
            Record front{}, rear{};
            front.x=40+4*sign; front.z=30;
            rear.x=40-6*sign; rear.z=30;
            lag.update(40-sign,30,40-sign,30);
            lag.update(40,30,40-sign,30);
            assert(!lag.replace(rear,front,true));
            assert(lag.rowAhead(front) && lag.behindCamera(rear,lag.range(rear)));
            assert(!lag.rowAhead(rear));
            front.x=40+5*sign;
            assert(!lag.rowAhead(front) && lag.rowAhead(front,true));
            assert(lag.behindCamera(rear,6,true) && !lag.behindCamera(rear,6));
            assert(!lag.trailingEnd(rear,6)); // Only one tile of advantage.
            rear.x=40-7*sign;
            assert(lag.range(rear)==6 && lag.trailingEnd(rear,lag.range(rear)));
            assert(!lag.trailingEnd(rear,5)); // Camera is too close.
            rear.x=40+7*sign;
            assert(!lag.trailingEnd(rear,6)); // Ahead, not behind.
            rear.x=40-6*sign;
            front.z=36;
            assert(!lag.rowAhead(front,true)); // Outside the approaching row.
            front.z=30;
            front.x=40+4*sign;
            rear.x=40-5*sign;
            assert(!lag.behindCamera(rear,5));
            lag.update(40-sign,30-sign,40-sign,30);
            assert(!lag.rowAhead(front));
            lag.update(40,30,40-sign,30);
            assert(!lag.rowAhead(front)); // Diagonal.
            lag.update(40,29,40,29);
            lag.update(40,30,40,29);
            front.x=rear.x=40;
            front.z=34; rear.z=24;
            assert(lag.rowAhead(front) && lag.behindCamera(rear,lag.range(rear)));
            assert(!lag.behindCamera(rear,4));
            front.z=35;
            assert(!lag.rowAhead(front) && lag.rowAhead(front,true));
            assert(!lag.behindCamera(rear,4,true));
            rear.z=23;
            assert(lag.trailingEnd(rear,lag.range(rear)));
            lag.update(41,31,40,30);
            assert(!lag.rowAhead(front,true));
        }
#ifdef OUTDOOR_HARDWARE32
        {
            Stream rows{};
            Layout line{};
            ActiveSet vacant{};
            rows.view.update(41,27,41,27);
            for (unsigned i=0;i<3;++i) {
                line.pieces[i].item=i ? 0x2D42 : 0x04012A28;
                line.pieces[i].x=39+i;
                line.pieces[i].z=21;
                rows.nearby.set(i);
            }
            auto pick=[&](){ return rows.next(line,vacant,false,false,nullptr,Stream::Tie::Plain); };
            assert(rows.next(line,vacant)==0);
            assert(pick()==1 && rows.tied==3);
#ifdef OUTDOOR_SPARE_TRIAL
            {
                Stream fill{};
                Layout row{};
                fill.view.update(41,22,41,22);
                row.pieces[0].item=0x2F28;
                row.pieces[1].item=0x04012A28;
                for (unsigned i=0;i<2;++i) {
                    row.pieces[i].x=40+i;
                    row.pieces[i].z=31;
                    fill.nearby.set(i);
                }
                auto south=[&](bool group=true) {
                    return fill.next(row,vacant,group,false,nullptr,Stream::Tie::SouthGroup);
                };
                assert(fill.next(row,vacant,true)==0);
                assert(south()==1 && south(false)==0);
                row.pieces[1].support=1;
                assert(south()==0);
                row.pieces[1].support=0;
                row.pieces[1].z=32;
                assert(south()==0);
                row.pieces[0].z=row.pieces[1].z=13;
                assert(south()==0);
            }
            {
                View approach{};
                approach.update(41,17,41,17);
                approach.update(41,18,41,18);
                Stream blocked{};
                assert(!blocked.eastByVisitor(line,approach));
                blocked.nearby.set(0);
                blocked.waitForVisitor(0,{1,39,21,1,1,0});
                assert(blocked.eastByVisitor(line,approach));
                line.pieces[0].z=22;
                assert(!blocked.eastByVisitor(line,approach));
                line.pieces[0].z=21;
                approach.dz=-1;
                assert(!blocked.eastByVisitor(line,approach));
                approach.dz=1;
                blocked.nearby.set(1);
                blocked.waitForVisitor(1,{1,40,21,1,1,0});
                assert(!blocked.eastByVisitor(line,approach));
                blocked.visitors[0].width=blocked.visitors[1].width=2;
                assert(!blocked.wideQueue(approach));
                blocked.nearby.set(2);
                blocked.waitForVisitor(2,{1,42,25,1,1,0});
                assert(!blocked.wideQueue(approach));
                blocked.visitors[2].width=2;
                assert(blocked.wideQueue(approach));
                blocked.nearby.set(3);
                blocked.waitForVisitor(3,{1,42,29,1,1,0});
                assert(blocked.wideQueue(approach));
                approach.dz=-1;
                assert(!blocked.wideQueue(approach));
            }
            auto east=[&](){ return rows.next(line,vacant,false,false,nullptr,Stream::Tie::East); };
            assert(east()==2 && rows.tied==3);
            rows.view.update(41,26,41,26);
            assert(east()==0); // Inside six tiles keep normal priority.
            rows.view.update(41,27,41,27);
            line.pieces[0].z=22;
            assert(east()==0); // Never skip a closer record.
            line.pieces[0].z=21;
            line.pieces[2].support=1;
            assert(east()==1); // Missing support.
            line.pieces[2].support=0;
#endif
            line.pieces[3]=line.pieces[1];
            line.pieces[1].support=4;
            vacant.records.set(3);
            auto floorPick=[&](){ return rows.next(line,vacant,false,false,nullptr,Stream::Tie::PlainFloor); };
            auto topPick=[&](){ return rows.next(line,vacant,false,false,nullptr,Stream::Tie::PlainTop); };
            assert(pick()==1 && floorPick()==2 && topPick()==1);
            line.pieces[0].item=0x2D42;
            assert(pick()==0 && topPick()==1);
            line.pieces[3].z=20;
            assert(topPick()==0); // An attachment cannot jump a nearer floor piece.
            line.pieces[3].z=21;
            vacant.records.clear(3);
            assert(topPick()==0); // The parent must already be live.
            vacant.records.set(3);
            line.pieces[1].item=0x04012A28;
            assert(topPick()==0); // A custom attachment does not win a plain tie.
            line.pieces[1].item=0x2D42;
            line.pieces[0].item=0x04012A28;
            rows.dormant.set(2);
            assert(floorPick()==0);
            rows.dormant.set(0);
            assert(floorPick()==1); // A lone attachment is still eligible.
            rows.dormant={};
            vacant.records.clear(3);
            line.pieces[1].support=0;
            rows.deferred.set(1);
            assert(pick()==2);
            rows.dormant.set(2);
            assert(pick()==0);
            rows.deferred.clear(1);
            rows.view.update(41,26,41,26);
            assert(pick()==0); // Inside six tiles the first record wins.
            rows.view.update(41,28,41,28);
            line.pieces[0].z=22;
            assert(pick()==0); // Never overtake a closer variant.
            line.pieces[0].z=21;
            line.pieces[1].item=0x08022A28;
            assert(pick()==0);
        }
        {
            Stream rows{};
            Layout line{};
            ActiveSet vacant{};
            rows.view.update(45,28,45,28);
            rows.view.update(44,28,45,28);
            for (unsigned n=0;n<4;++n) {
                line.pieces[n].item=0x2D42;
                line.pieces[n].x=39;
                line.pieces[n].z=25+2*n;
                rows.nearby.set(n);
            }
            assert(rows.next(line,vacant)==0 && rows.tied==4);
            rows.deferred.set(0);
            assert(rows.next(line,vacant)==1 && rows.tied==3);
            assert(rows.next(line,vacant,false,true)==1 && !rows.moreAhead);
            line.pieces[3].x=38; // Six tiles ahead of the westbound player.
            assert(rows.next(line,vacant,false,true)==1 && rows.moreAhead);
            rows.dormant.set(3);
            assert(rows.next(line,vacant,false,true)==1 && !rows.moreAhead);
            rows.dormant.clear(3);
            rows.deferred.set(3);
            assert(rows.next(line,vacant,false,true)==1 && !rows.moreAhead);
            rows.deferred.clear(3);
            ActiveSet present{};
            present.add(0,3,true);
            assert(rows.next(line,present,false,true)==1 && !rows.moreAhead);
            line.pieces[3].support=1;
            assert(rows.next(line,vacant,false,true)==1 && !rows.moreAhead);
            line.pieces[3].support=0;
            line.pieces[3].x=50;
            assert(rows.next(line,vacant,false,true)==1 && !rows.moreAhead);
            line.pieces[3].x=38;
            assert(rows.next(line,vacant)==1 && !rows.moreAhead);
            line.pieces[3].x=41;
            assert(rows.next(line,vacant)==3 && rows.tied==1);
            rows.nearby={};
            assert(rows.next(line,vacant)==layoutSlots && !rows.tied);
        }
#endif
        {
            Stream north{};
            north.view.update(41,36,41,36);
            north.view.update(41,35,41,36);
            const View order=north.view.replacementView(true);
            assert(order.z==34 && order.cz==34 && order.dz==-1);
            assert(north.view.z==35 && north.view.cz==36);
            assert(north.view.replacementView(false).z==35);
            Layout corridor{};
            ActiveSet empty{};
            for (unsigned n=0;n<2;++n) {
                corridor.pieces[n].item=0x2D42;
                corridor.pieces[n].x=40;
                corridor.pieces[n].z=n ? 30 : 40;
                north.nearby.set(n);
            }
            assert(north.next(corridor,empty)==0);
            assert(order.range(corridor.pieces[1])==4);
            assert(order.range(corridor.pieces[0])==6);
            assert(north.next(corridor,empty,false,true)==0);
            assert(north.next(corridor,empty,false,true,&order)==1);
#ifdef OUTDOOR_SPARE_TRIAL
            auto rear=north.view;
            assert(!rear.trimRear(false,false) && !rear.trimRear(true,true));
            assert(rear.cz==36 && rear.trimRear(true,false));
            assert(rear.z==35 && rear.cz==35 && north.view.cz==36);
            assert(north.next(corridor,empty,false,true,&rear)==1);
            assert(!rear.trimRear(true,false));
            rear=north.view;
            rear.dx=1;
            assert(!rear.trimRear(true,false));
            rear.dx=0;
            rear.dz=1;
            assert(!rear.trimRear(true,false));
            Stream leaving{};
            leaving.view=north.view;
            leaving.visitorCount=1;
            Layout rows{};
            rows.pieces[0].item=rows.pieces[1].item=0x2D42;
            rows.pieces[0].x=rows.pieces[1].x=41;
            rows.pieces[0].z=45;
            rows.pieces[1].z=25;
            leaving.nearby.set(0);
            leaving.nearby.set(1);
            auto choose=[&](bool narrow) {
                return leaving.next(rows,empty,false,false,nullptr,Stream::Tie::Plain,narrow);
            };
            assert(choose(false)==0 && choose(true)==1);
            leaving.nearby.clear(1);
            assert(choose(true)==layoutSlots && leaving.nearby.has(0));
            rows.pieces[0].z=44;
            assert(choose(true)==0);
            rows.pieces[0].z=45;
            leaving.view.dz=1;
            assert(choose(true)==0);
            leaving.view.dz=-1;
            leaving.visitorCount=0;
            assert(choose(true)==0);

            // A trailing camera can move before the player changes tiles.
            // Keep the table eligible for the turn without spawning its
            // lamp first. A diagonal step also ends the straight cutoff.
            leaving.visitorCount=1;
            leaving.view=north.view;
            rows.pieces[1].item=0x2C7E;
            rows.pieces[1].z=46;
            rows.pieces[1].support=1;
            leaving.nearby.set(1);
            assert(leaving.view.update(41,35,41,37));
            assert(choose(true)==layoutSlots);
            assert(leaving.view.update(41,36,41,35));
            assert(choose(true)==0);
            ActiveSet tableOnly{};
            tableOnly.add(0,0,true);
            auto top=[&]() {
                return leaving.next(rows,tableOnly,false,false,nullptr,Stream::Tie::Plain,true);
            };
            assert(top()==1);
            assert(leaving.view.update(41,35,41,36));
            assert(top()==layoutSlots);
            assert(leaving.view.update(42,34,41,35));
            assert(top()==1);
            assert(leaving.view.update(42,35,41,34));
            assert(choose(true)==0 && top()==1);
#endif
            // The two northern candidates must keep their real order.
            corridor.pieces[0].x=44;
            corridor.pieces[0].z=32;
            corridor.pieces[1].z=31;
            assert(north.next(corridor,empty,false,true,&order)==0);
            assert(north.view.z==35 && north.view.cz==36);
            north.view.update(41,36,41,35);
            assert(north.view.replacementView(true).z==36);
            north.view.update(42,35,42,35);
            assert(north.view.replacementView(true).z==35);
            north.view.update(42,22,42,22);
            assert(north.view.replacementView(true).z==22);
        }
        View approach{};
        Record old{}, incoming{};
        old.x=34; old.z=30;
        incoming.x=44; incoming.z=30;
        approach.update(39,30,39,30);
        approach.update(40,30,40,30);
        assert(!approach.replace(old,incoming));
        assert(approach.replace(old,incoming,true));
        old.x=35;
        assert(!approach.replace(old,incoming,true)); // Only one tile farther.
        incoming.x=43;
        assert(approach.replace(old,incoming,true));
        incoming.x=37;
        assert(!approach.replace(old,incoming,true)); // Behind the walker.
        incoming.x=40; incoming.z=33;
        assert(!approach.replace(old,incoming,true)); // Perpendicular.
        approach.update(40,29,40,29);
        approach.update(40,30,40,30);
        assert(approach.replace(old,incoming,true));
        approach.update(32,30,32,30);
        approach.update(40,30,40,30);
        assert(!approach.replace(old,incoming,true)); // Warp clears direction.
        // Support numbers and shelf indices must survive beyond 127.
        Layout high{key,18,{}};
        high.pieces[179]={0x29E4,65,68,2,11,179,112,0,0,0};
        high.pieces[127]={0x2F28,65,68,2,12,127,112,2,0,180};
        file.encode(high);
        assert(file.decode(key,loaded) && sameLayout(high,loaded));
        Stream next{};
        ActiveSet group{};
        next.refresh(loaded,65,68,65,68);
        assert(!next.deferred.any());
        next.deferred.set(179);
        next.deferred.set(127);
        assert(next.deferred.any());
        assert(next.next(loaded,group)==layoutSlots);
        assert(!next.deferred.any());
        assert(next.next(loaded,group)==179);
        group.add(23,179,false);
        assert(next.next(loaded,group)==127);
        group.add(0,127,false);
        assert(next.next(loaded,group)==layoutSlots);
        high.pieces[127].support=181;
        file.encode(high);
        assert(!file.decode(key,loaded));
    }
    {
        Layout stack{key,2,{}};
        stack.pieces[23]={0x29E4,65,68,2,11,1,112,0,0,0};
        stack.pieces[0]={0x2F28,65,68,2,12,2,112,2,0,24};
        stack.pieces[1]={0x2BA3,64,68,3,13,3,112,0,0,24};
        assert(stack.valid() && stack.carries(23));
        file.encode(stack);
        assert(file.bytes[3]==5 && file.decode(key,loaded) && sameLayout(stack,loaded));
        file.put(0,0x04414C50);
        file.put(oldSize-4,fingerprint(file.bytes,oldSize-4));
        assert(file.decode(key,loaded,oldSize) && sameLayout(stack,loaded));
        auto shape=[](const uint32_t* id)->unsigned {
            return *id==0x2D31 ? 1 : *id==0x2E71 ? 2 : 0;
        };
        bool hasChildren=false;
        assert(stack.topAt(23,65,68,shape,&hasChildren)==0 && hasChildren);
        assert(stack.topAt(23,64,68,shape)==1);
        assert(stack.topAt(23,64,69,shape,&hasChildren)==layoutSlots && hasChildren);
        assert(stack.topAt(22,64,69,shape,&hasChildren)==layoutSlots && !hasChildren);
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
            int ax=-1,az=-1;
            turns.pieces[2]={0x2BA3,66,69,0,13,3,112,0,0,1};
            assert(!turns.turnArea(1,base,66,68,3,shape,ax,az,area));
            assert(!turns.turnArea(1,base,65,69,3,shape,ax,az,area));
            assert(turns.turnArea(1,base,65,68,3,shape,ax,az,area));
            turns.pieces[2]={};
            const auto before=turns;
            for (int k=0;k<4;++k) {
                const uint8_t next=(tv.rotation+1)%4;
                assert(turns.turnArea(1,base,66,68,next,shape,ax,az,area));
                assert(area.covers(66,68) && area.covers(ax,az));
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
        Stream stream{};
        ActiveSet active{};
        stream.refresh(stack,65,68,65,68);
        assert(stream.next(stack,active)==23);
        active.add(0,23,false);
        assert(stream.next(stack,active)==0);
        active.remove(0,23);
        shelves[1]=emptyItem;
        assert(stream.reconcile(stack,s,active,layoutSlots));
        assert(!stack.carries(23) && !stack.pieces[0].item && shelves[2]==0x2F28);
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
