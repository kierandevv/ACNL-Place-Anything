#include "layout.hpp"
#include "pocket.hpp"
#include <cassert>
#include <fstream>
#include <iostream>

using namespace outdoor;
using acnl_outdoor::Placement;

// A blocked cell can represent a tree, building, cliff edge or dropped item.
// Exercise the same reservation code as the game, including the final cell.
struct Obstacle { unsigned x,z; };
static bool clear(void* ctx,uint16_t x,uint16_t z) {
    const auto& b=*static_cast<Obstacle*>(ctx);
    return b.x!=x || b.z!=z;
}

static void roundTrip(const Layout& before) {
    LayoutFile file{};
    Layout after{};
    file.encode(before);
    assert(file.decode(before.key,after) && sameLayout(before,after));
}

static unsigned upperShape;
static unsigned shapeOf(const uint32_t*) { return upperShape; }

static unsigned check(unsigned id,unsigned shape,bool upper) {
    unsigned denied=0;
    for (unsigned r=0;r<4;++r) {
        auto target=front(42,42,uint16_t((r^2)<<14));
        assert(target.rotation==r);
        int x=0,z=0;
        Placement p{};
        assert(findAnchor(id,shape,target.x,target.z,r,42,42,
            [&](Placement area){ p=area; return true; },x,z));
        assert(p.covers(target.x,target.z) && !p.covers(42,42));
        assert(p.width*p.height==footprintCells(shape));
        Obstacle obstacle{};
        const acnl_outdoor::Map map{96,80,clear,&obstacle};
        Previews grid{};
        size_t slot=0;
        for (unsigned i=p.x;i<p.endX();++i)
            for (unsigned j=p.y;j<p.endY();++j) {
                obstacle={i,j};
                assert(!grid.reserve(12,p,map,slot));
                assert(!grid.cells.get(0));
                ++denied;
            }
        // A full wall just beyond the front tile blocks any deeper footprint.
        // Let the real anchor search try all its off-centre alternatives.
        const int dx=int(target.x)-42,dz=int(target.z)-42;
        const int wallX=42+2*dx,wallZ=42+2*dz;
        int ax=0,az=0;
        const bool fits=findAnchor(id,shape,target.x,target.z,r,42,42,
            [&](Placement a){
                return dx ? !a.covers(wallX,target.z) : !a.covers(target.x,wallZ);
            },ax,az);
        assert(fits==(dx ? p.endX()-p.x==1 : p.endY()-p.y==1));
        obstacle={0,0};
        assert(grid.reserve(12,p,map,slot));
        assert(!grid.reserve(13,p,map,slot));
        Layout town{1,1,{}};
        town.pieces[0]={id,uint8_t(x),uint8_t(z),uint8_t(r),12,179,112,0,0,0};
        roundTrip(town);
        if (!upper) continue;
        upperShape=shape;
        Placement table{0x29F0,40,40,2,2,0};
        assert(findAnchor(id,shape,40,41,r,-1,-1,
            [&](Placement area){ return town.fitsOn(1,table,area,shapeOf); },x,z));
        town.pieces[0]={id,uint8_t(x),uint8_t(z),uint8_t(r),12,179,112,0,0,2};
        town.pieces[1]={table.item,40,40,0,13,178,112,0,0,0};
        const Layout initial=town;
        for (unsigned turn=0;turn<4;++turn) {
            Placement top{};
            assert(town.upperBounds(0,shapeOf,top));
            assert(town.fitsOn(1,table,top,shapeOf,0));
            assert(!town.fitsOn(1,table,top,shapeOf));
            assert(town.topAt(1,top.x,top.y,shapeOf)==0);
            roundTrip(town);
            auto next=table;
            next.quarterTurns=(turn+1)%4;
            town.carry(1,table,next,shapeOf);
            town.pieces[1].rotation=next.quarterTurns;
            table=next;
        }
        assert(sameLayout(initial,town));
    }
    return denied;
}

int main(int argc,char** argv) {
    if (argc==1) {
        for (unsigned s=0;s<5;++s) assert(check(0x29DF,s,s<=2)==4*footprintCells(s));
        return 0;
    }
    // tools/check.py verifies the local catalog revision before passing it in.
    std::ifstream file(argv[1],std::ios::binary);
    file.seekg(0x9df*30);
    unsigned floors=0,walls=0,tops=0,denied=0;
    for (unsigned id=0x29DF;id<=0x30CB;++id) {
        unsigned char record[30];
        file.read(reinterpret_cast<char*>(record),sizeof(record));
        assert(file && record[10]==5);
        const auto mount=record[25]>>4;
        if (mount==4 || mount==5) { ++walls; continue; }
        const bool upper=mount==2 || mount==3;
        denied+=check(id,record[23]&15,upper);
        ++floors;
        if (upper) ++tops;
    }
    assert(floors==1654 && walls==119 && tops==442);
    std::cout<<floors*4<<" floor orientations, "<<denied<<" blocked cells, "
             <<tops<<" tabletop items, "<<walls<<" wall exclusions\n";
}
