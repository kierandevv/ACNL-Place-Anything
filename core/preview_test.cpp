#include "preview.hpp"
#include <cassert>
#include <cmath>
#include <fstream>
using namespace outdoor;

// Optional independent comparison with the user's verified EUR executable.
static void checkTable(const char* path) {
    std::ifstream code(path,std::ios::binary);
    assert(code);
    auto word=[&](uint32_t address) {
        assert(address>=0x100000);
        code.seekg(address-0x100000);
        unsigned char v[4];
        code.read(reinterpret_cast<char*>(v),4);
        assert(code);
        return uint32_t(v[0]) | uint32_t(v[1])<<8 | uint32_t(v[2])<<16 | uint32_t(v[3])<<24;
    };
    for (unsigned shape=0;shape<5;++shape) {
        const unsigned table=word(0x952A08+4*shape);
        const unsigned count=word(table+16)&255;
        assert(count==footprintCells(shape));
        for (unsigned turn=0;turn<4;++turn) {
            acnl_outdoor::Placement p{};
            assert(footprint(1,shape,30,30,turn,10,10,p));
            const unsigned offsets=word(table+4*turn);
            bool cells[3][3]={};
            int sumX=0,sumZ=0;
            for (unsigned i=0;i<count;++i) {
                int x=int32_t(word(offsets+8*i)), z=int32_t(word(offsets+8*i+4));
                assert(x>=-1 && x<=1 && z>=-1 && z<=1);
                assert(!cells[z+1][x+1]);
                cells[z+1][x+1]=true;
                sumX+=32*(30+x)+16;
                sumZ+=32*(30+z)+16;
            }
            assert(p.centerX()*int(count)==sumX && p.centerZ()*int(count)==sumZ);
            for (int x=29;x<=31;++x) for (int z=29;z<=31;++z)
                assert(p.covers(x,z)==cells[z-29][x-29]);
        }
    }
}

int main(int argc,char** argv) {
    if (argc==2) checkTable(argv[1]);
    {
        Previews tops{};
        size_t index=0;
        for (unsigned i=0;i<previewSlots;++i)
            assert(tops.reserveTop(index) && index==i);
        assert(tops.upper==(UINT32_MAX>>(32-previewSlots)));
        assert(!tops.reserveTop(index));
        tops.release(previewSlots-1);
        assert(tops.reserveTop(index) && index==previewSlots-1);
    }
    // The player is a circle, including at corners of rotated pieces.
    for (unsigned shape=0;shape<5;++shape) for (unsigned turn=0;turn<4;++turn) {
        acnl_outdoor::Placement p{};
        assert(footprint(1,shape,40,29,turn,-1,-1,p));
        const float cx=p.centerX(),cz=p.centerZ();
        assert(!clearOfPlayer(p,{cx,cz}));
        assert(coversSnowball(p,{cx,cz}));
        const float left=p.x*32,top=p.y*32,right=p.endX()*32,bottom=p.endY()*32;
        assert(coversSnowball(p,{left,top}));
        assert(coversSnowball(p,{right-.01f,bottom-.01f}));
        assert(!coversSnowball(p,{right,cz}));
        assert(!coversSnowball(p,{cx,bottom}));
        assert(!coversSnowball(p,{left-.01f,cz}));
        assert(!coversSnowball(p,{cx,top-.01f}));
        for (int sx:{-1,1}) for (int sz:{-1,1}) {
            const float x=32*(sx<0 ? p.x : p.endX());
            const float z=32*(sz<0 ? p.y : p.endY());
            assert(!clearOfPlayer(p,{x+sx*14.99f,cz}));
            assert(!clearOfPlayer(p,{cx,z+sz*14.99f}));
            assert(clearOfPlayer(p,{x+sx*15.f,cz}));
            assert(clearOfPlayer(p,{cx,z+sz*15.f}));
            assert(!clearOfPlayer(p,{x+sx*10.f,z+sz*10.f}));
            assert(clearOfPlayer(p,{x+sx*11.f,z+sz*11.f}));
            assert(clearOfPlayer(p,{x+sx*9.f,z+sz*12.f}));
        }
    }
    Structure buildings[townStructures]{};
    static_assert(sizeof(buildings)==0xE8,"SvStrc town and event entries");
    for (auto& b:buildings) b={0xFC,65,65};
    assert(!townReserved(buildings,56,65,65));
    for (unsigned id=0;id<256;++id) {
        buildings[55]={uint16_t(0x100|id),65,65};
        const bool entrance=id<4 || (id>=8 && id<=17) || (id>=76 && id<=78) ||
            (id>=80 && id<=88) || id==94 || id==95 || id==96;
        for (int z=63;z<=69;++z) for (int x=62;x<=68;++x)
            assert(townReserved(buildings,56,x,z)==(entrance && x==65 && z>=65 &&
                z<=((id>=81 && id<=83) ? 68 : 67)));
    }
    const Structure project{0x1BE,65,65};
    buildings[55]={0xBE,65,65};
    assert(townReserved(buildings,townStructures,65,65,&project));
    assert(!townReserved(buildings,townStructures,65,66,&project));
    assert(!townReserved(buildings,townStructures,65,65));
    buildings[55]={0xBE,64,65};
    assert(!townReserved(buildings,townStructures,64,65,&project));
    assert(!townReserved(buildings,townStructures,65,65,&project));
    buildings[55]={0xBD,65,65};
    buildings[56]=project;
    assert(!townReserved(buildings,townStructures,65,65,&project));
    buildings[56]={0xFC,0,0};
    const Structure empty{0x1FC,65,65};
    buildings[55]=empty;
    assert(!townReserved(buildings,townStructures,65,65,&empty));
    buildings[55]={0x58,65,65};
    for (unsigned i=56;i<townStructures;++i) {
        buildings[i]={uint16_t(i==56 ? 0x5E : 0x60),91,43};
        assert(townReserved(buildings,townStructures,91,45));
        assert(!townReserved(buildings,townStructures,91,46));
        buildings[i]={0xFC,91,43};
        assert(!townReserved(buildings,townStructures,91,45));
    }
    auto freeTile=[](void* data,uint16_t x,uint16_t z) {
        return !townReserved(static_cast<const Structure*>(data),56,x,z);
    };
    acnl_outdoor::Map town{96,80,freeTile,buildings};
    acnl_outdoor::Registry<2> accessGrid;
    size_t table=0;
    using acnl_outdoor::Result;
    assert(accessGrid.place({0x29E4,64,67,2,1,0},town,table)==Result::blocked);
    assert(accessGrid.place({0x29E4,64,68,2,1,0},town,table)==Result::ok);
    assert(accessGrid.move(table,64,67,0,town)==Result::blocked);
    assert(accessGrid.slotAt(65,68)==0 && accessGrid.slotAt(65,67)==-1);
    buildings[55]=project;
    auto freeDuringProject=[](void* data,uint16_t x,uint16_t z) {
        const auto entries=static_cast<const Structure*>(data);
        const Structure active{0xBE,65,65};
        return !townReserved(entries,townStructures,x,z,&active);
    };
    acnl_outdoor::Map construction{96,80,freeDuringProject,buildings};
    auto projectGrid=accessGrid;
    size_t blockedSlot=0;
    assert(projectGrid.place({0x29E4,64,65,2,1,0},construction,blockedSlot)==Result::blocked);
    assert(projectGrid.move(table,64,65,0,construction)==Result::blocked);
    assert(projectGrid.slotAt(65,68)==0 && projectGrid.slotAt(65,65)==-1);
    assert(projectGrid.move(table,64,65,0,town)==Result::ok);
    // Occupancy is evaluated again after a villager moves. A missing
    // actor between live entries must not hide the last actor.
    int npcX=65,npcZ=68;
    auto villagers=[&](unsigned i,nav::Point& point) {
        if (i==1) return false;
        point=i==0 ? nav::center(90,72) : nav::center(npcX,npcZ);
        return true;
    };
    const auto& displayed=*accessGrid.get(table);
    assert(clearOfVillagers(displayed,0,villagers));
    assert(clearOfVillagers(displayed,2,villagers));
    assert(!clearOfVillagers(displayed,3,villagers));
    ++npcX;
    assert(clearOfVillagers(displayed,3,villagers));
    for (unsigned rotation=0;rotation<4;++rotation) {
        acnl_outdoor::Placement large{1,40,40,3,2,uint8_t(rotation)};
        for (npcX=39;npcX<=43;++npcX) for (npcZ=39;npcZ<=43;++npcZ)
            assert(clearOfVillagers(large,3,villagers)!=large.covers(npcX,npcZ));
    }
    acnl_outdoor::Placement p{};
    assert(!footprint(1,5,20,20,0,0,0,p));
    assert(!footprint(1,0,20,20,4,0,0,p));
    assert(!footprint(1,1,0,20,2,0,0,p));
    assert(!footprint(1,1,20,0,1,0,0,p));
    assert(!footprint(1,1,65535,20,0,0,0,p));
    assert(footprint(1,1,20,20,0,20,19,p));
    assert(p.covers(20,20) && p.covers(21,20) && !p.covers(22,20));
    assert(!footprint(1,1,20,20,1,20,19,p)); // would turn into player
    assert(p.covers(21,20)); // rejected rotation preserved old bounds
    assert(footprint(1,1,20,20,1,19,20,p));
    assert(p.covers(20,19) && !p.covers(21,20));
    for (unsigned shape=0;shape<5;++shape) for (unsigned turn=0;turn<4;++turn) {
        assert(footprint(1,shape,20,20,turn,10,10,p));
        assert(p.width*p.height==footprintCells(shape) && p.covers(20,20));
        for (int x=19;x<=21;++x) for (int z=19;z<=21;++z) {
            acnl_outdoor::Placement q{};
            assert(footprint(1,shape,20,20,turn,x,z,q)!=p.covers(x,z));
        }
    }
    for (unsigned shape=0;shape<=4;++shape) for (unsigned dir=0;dir<4;++dir) {
        const int dx[]={0,1,0,-1},dz[]={1,0,-1,0};
        int px=40+dx[dir],pz=40+dz[dir],x=-1,z=-1;
        auto clear=[](const acnl_outdoor::Placement&) { return true; };
        assert(findAnchor(1,shape,40,40,dir,px,pz,clear,x,z));
        assert(footprint(1,shape,x,z,dir,px,pz,p) && p.covers(40,40));
        assert(!p.covers(px,pz));
        // A two-cell item can straddle the front tile from either side.
        // Rejecting one side must leave the other available in all facings.
        if (shape==1) {
            int tx=-1,tz=-1;
            unsigned calls=0;
            auto otherSide=[&](const acnl_outdoor::Placement& q) {
                ++calls;
                return q.x!=p.x || q.y!=p.y;
            };
            assert(findAnchor(1,shape,40,40,dir,px,pz,otherSide,tx,tz));
            assert(calls==2 && (tx!=x || tz!=z));
            acnl_outdoor::Placement alternate{};
            assert(footprint(1,shape,tx,tz,dir,px,pz,alternate));
            assert(alternate.covers(40,40) && !alternate.covers(px,pz));
        }
        if (shape==3) {
            const int sx[]={-16,0,16,0},sz[]={0,16,0,-16};
            const int wx=p.centerX()+sx[dir],wz=p.centerZ()+sz[dir];
            assert(slideOrigin(p,x,z,wx,wz));
            assert(!slideOrigin(p,x,z,p.centerX()-sx[dir],p.centerZ()-sz[dir]));
            const int mx=p.centerX()-sx[dir], mz=p.centerZ()-sz[dir];
            assert(farEnd(p,mx,mz,p.centerX()*100,p.centerZ()*100));
            assert(!farEnd(p,mx,mz,p.centerX()*100+1,p.centerZ()*100));
            for (int delta:{1,3}) {
                int rx=x,rz=z;
                auto mirror=p;
                for (unsigned step=1;step<=4;++step) {
                    const unsigned next=(dir+step*delta)%4;
                    assert(turnAnchor(mirror,next,mx,mz,rx,rz));
                    assert(footprint(1,shape,rx,rz,next,-1,-1,mirror));
                    assert(mirror.centerX()==mx+sx[next] && mirror.centerZ()==mz+sz[next]);
                }
                assert(rx==x && rz==z);
                int tx=x,tz=z;
                auto rotated=p;
                for (unsigned step=1;step<=4;++step) {
                    const unsigned next=(dir+step*delta)%4;
                    assert(turnAnchor(rotated,next,wx,wz,tx,tz));
                    assert(footprint(1,shape,tx,tz,next,-1,-1,rotated));
                    assert(slideOrigin(rotated,tx,tz,wx,wz));
                }
                assert(tx==x && tz==z);
            }
        } else {
            assert(slideOrigin(p,x,z,p.centerX(),p.centerZ()));
            assert(slideOrigin(p,x,z,x*32+16,z*32+16));
        }
        assert(!slideOrigin(p,x,z,p.centerX()+1,p.centerZ()));
        assert(!slideOrigin(p,px,pz,p.centerX(),p.centerZ()));
        auto reject=[](const acnl_outdoor::Placement&) { return false; };
        x=z=-1;
        assert(!findAnchor(1,shape,40,40,dir,px,pz,reject,x,z));
        assert(x==-1 && z==-1);
    }
    {
        using namespace acnl_outdoor;
        Registry<2> grid;
        const Map clear{96,80,[](void*,uint16_t,uint16_t){return true;},nullptr};
        auto level=[](const Placement&){return true;};
        Placement prior{},target{};
        size_t slot=2,other=2;
        assert(footprint(1,1,40,40,2,-1,-1,prior));
        assert(footprint(1,1,40,40,3,-1,-1,target));
        assert(grid.place(prior,clear,slot)==Result::ok);
        assert(!reserveTurn(grid,slot,target,40,41,clear,level));
        assert(grid.place({2,39,41,1,1,0},clear,other)==Result::ok);
        assert(!reserveTurn(grid,slot,target,40,39,clear,level));
        assert(grid.get(slot)->covers(39,40));
        grid.remove(other);
        assert(reserveTurn(grid,slot,target,40,39,clear,level));
        assert(grid.get(slot)->covers(40,41) && !grid.get(slot)->covers(39,40));
    }
    const unsigned expected[]={1,2,4,6,9};
    for (unsigned n=0;n<256;++n) {
        unsigned shape=n&15;
        assert(footprintCells(n)==(shape<5 ? expected[shape] : 0));
    }
    const acnl_outdoor::Map map{96,80,[](void*,uint16_t x,uint16_t){return x!=18;},nullptr};
    {
        acnl_outdoor::Registry<2> grid;
        size_t bed=2,other=2;
        using acnl_outdoor::Result;
        assert(footprint(0x2C81,1,19,20,2,20,20,p));
        assert(grid.place(p,map,bed)==Result::blocked && bed==2);
        assert(footprint(0x2C81,1,20,20,2,20,19,p));
        assert(grid.place(p,map,bed)==Result::ok);
        assert(grid.place({2,19,20,1,1,0},map,other)==Result::occupied);
        assert(grid.place({2,20,21,1,1,0},map,other)==Result::ok);
        assert(footprint(0x2C81,1,20,20,3,20,19,p));
        assert(grid.move(bed,p.x,p.y,3,map)==Result::occupied);
        assert(grid.get(bed)->covers(19,20) && grid.get(bed)->covers(20,20));
        assert(grid.remove(other)==Result::ok);
        assert(grid.move(bed,p.x,p.y,3,map)==Result::ok);
        assert(!grid.get(bed)->covers(19,20) && grid.get(bed)->covers(20,21));
        assert(grid.move(bed,20,79,3,map)==Result::outside);
        assert(grid.get(bed)->covers(20,21));
    }
    for (int q=0;q<4;++q) {
        int x=16,z=-16;
        localShift(q,x,z);
        localShift((4-q)%4,x,z);
        assert(x==16 && z==-16);
    }
    // Exercise every interpolated heading, including the native 0x555 steps.
    for (unsigned a=0;a<=0x4000;++a) {
        const double step=std::acos(-1.)/128;
        const double k=a/256;
        const double f=(a%256)/256.;
        const double expected=(1-f)*std::sin(k*step)+f*std::sin((k+1)*step);
        assert(std::abs(quarterSin(a)-expected)<1e-7);
    }
    for (int delta:{-1,1}) {
        for (unsigned a=0;a<=0x4000;a+=128) {
            float x=16,z=0;
            topTurnOffset(-16,-16*delta,delta,a,x,z);
            assert(std::abs(std::sqrt(x*x+z*z)-16)<.0013f);
            if (a==0) assert(x==16 && z==0);
            if (a==0x4000) assert(x==0 && z==-16*delta);
            float rx=0,rz=-16*delta;
            topTurnOffset(16,16*delta,-delta,0x4000-a,rx,rz);
            assert(std::abs(x-rx)<.001f && std::abs(z-rz)<.001f);
            topTurnOffset(0,0,delta,a,x,z);
            assert(std::abs(x-rx)<.001f && std::abs(z-rz)<.001f);
        }
    }
    int xLocal=16,zLocal=0;
    localShift(1,xLocal,zLocal);
    assert(xLocal==0 && zLocal==16);
    const acnl_outdoor::Placement wide{1,65,68,2,1,0};
    // Stand south of the eastern cell. A left turn must go north.
    for (int delta:{-1,1}) {
        int ax=65,az=68;
        auto pair=wide;
        for (int step=0;step<4;++step) {
            unsigned next=(pair.quarterTurns+4+delta)%4;
            assert(turnAnchor(pair,next,2128,2192,ax,az));
            assert(footprint(1,1,ax,az,next,-1,-1,pair));
            assert(pair.covers(66,68));
            if (!step) {
                assert(pair.covers(66,69)==(delta==1));
                assert(pair.covers(66,67)==(delta==-1));
            }
        }
        assert(ax==65 && az==68);
        assert(!turnAnchor(wide,1,2112,2192,ax,az));
        assert(turnAnchor(wide,1,2096,2192,ax,az) && ax==65 && az==68);
    }
    assert(farEnd(wide,2128,2192,211200,219200));
    assert(!farEnd(wide,2128,2192,212800,219200));
    assert(!farEnd(wide,2160,2192,211200,219200));
    {
        uint32_t links[]={1,~0u,3,~0u};
        uint32_t count=2;
        assert(!linkChild(links,count,0,2,1) && links[1]==~0u);
        assert(!linkChild(links,count,0,38,0) && !linkChild(links,count,0,0,0));
        assert(linkChild(links,count,0,3,0) && links[1]==~0u);
        assert(linkChild(links,count,0,2,0) && links[1]==2);
        assert(linkChild(links,count,0,4,0) && links[3]==4);
        assert(!linkChild(links,count,0,5,0) && count==4);
        for (unsigned i=0;i<32;++i) {
            removeChild(links,count,2);
            assert(count==3 && links[1]==~0u);
            removeChild(links,count,2);
            assert(count==3);
            assert(linkChild(links,count,0,2,0) && count==4);
        }
        assert(links[0]==1 && links[1]==2 && links[2]==3 && links[3]==4);
    }
    Previews state{};
    size_t a=previewSlots,b=previewSlots;
    assert(state.reserveTop(a) && a==0);
    assert(state.reserve(14,{1,20,20,1,1,0},map,b) && b==1);
    state.release(a);
    assert(state.reserve(12,{1,21,20,1,1,0},map,a) && a==0);
    for (unsigned i=2;i<previewSlots;++i) assert(state.reserveTop(b) && b==i);
    assert(!state.reserveTop(b));
    state=Previews{};
    assert(!state.reserve(16,{1,20,20,1,1,0},map,a));
    assert(!state.reserve(14,{1,18,20,1,1,0},map,a));
    assert(state.reserve(14,{1,20,20,1,1,0},map,a));
    assert(!state.reserve(12,{2,20,20,1,1,0},map,b));
    assert(state.reserve(12,{2,21,20,1,1,0},map,b) && a!=b);
    size_t c=previewSlots;
    assert(state.reserve(10,{3,22,20,1,1,0},map,c) && c!=a && c!=b);
    for (unsigned n=3;n<previewSlots;++n) {
        size_t slot=previewSlots;
        assert(state.reserve(11,{n+1,uint16_t(20+n),20,1,1,0},map,slot) && slot==n);
    }
    assert(!state.reserve(11,{7,57,20,1,1,0},map,c));
    assert(roomOnStage(2,0));
    assert(!roomOnStage(3,96*1024-1));
    assert(roomOnStage(previewSlots-1,96*1024));
    assert(state.cells.remove(b)==acnl_outdoor::Result::ok);
    assert(!state.cells.get(b) && state.cells.get(a));
    assert(state.reserve(12,{1,21,20,1,1,0},map,b));
    state=Previews{};
    assert(!state.cells.get(a) && !state.cells.get(b));
    float y=16,vy=10;
    assert(!liftFlight(NAN,20,y,vy) && !liftFlight(112,0,y,vy));
    assert(liftFlight(112,20,y,vy) && y==128);
    assert(std::abs(y+20*vy-216)<0.001f);
    assert(!liftFlight(112,20,y,vy));
}
