#pragma once
#include "placement.hpp"
#include "stage.hpp"
#include "navigation.hpp"

namespace outdoor {
// EUR WA SvStrc entries in the town's building list. The low byte is the
// building ID. The first four IDs are player houses, regardless of slot.
struct Structure {
    uint16_t id;
    uint8_t x,z;
};
static_assert(sizeof(Structure)==4,"Unexpected structure entry size");
constexpr unsigned regularStructures=56;
constexpr unsigned townStructures=regularStructures+2; // Regular buildings followed by event slots.
// Preserve the front corridor from the anchor to the exit position.
// Homes, police stations, cafe, town hall, station and Re-Tail use the centre.
// Katrina, a visiting camper and Redd use the same two front cells.
// Keep the empty campsite (C6) available until the tent (5F) appears.
// A project can precede the field wall. Require its matching regular
// structure so a cancelled project or event slot cannot hide furniture.
inline bool townReserved(const Structure* entries,unsigned count,int x,int z,
                         const Structure* project=nullptr) {
    for (unsigned i=0;i<count;++i) {
        const auto& b=entries[i];
        if (x!=b.x || z<b.z || z>b.z+3) continue;
        const unsigned id=b.id&255;
        if (project && z==b.z && i<regularStructures && id<0xFC &&
            x==project->x && z==project->z && id==(project->id&255)) return true;
        // Renovated town halls exit one tile farther south than classic.
        if (z==b.z+3 && (id<0x51 || id>0x53)) continue;
        if (id<4 || (id>=8 && id<=0x11) || (id>=0x4C && id<=0x58 && id!=0x4F) ||
            (id>=0x5E && id<=0x60)) return true;
    }
    return false;
}
// The player's collision circle can overlap a returning floor piece
// even when the player stands on a different tile. Exact contact is safe.
inline bool clearOfPlayer(const acnl_outdoor::Placement& area,nav::Point player) {
    const auto gap=[](float pos,float low,float high) {
        return pos<low ? low-pos : pos>high ? pos-high : 0.f;
    };
    const float dx=gap(player.x,area.x*32,area.endX()*32);
    const float dz=gap(player.z,area.y*32,area.endY()*32);
    return dx*dx+dz*dz>=15.f*15.f;
}

// Match the town construction check for loose snowballs. The far edges
// belong to the neighbouring tiles, including on a rotated footprint.
inline bool coversSnowball(const acnl_outdoor::Placement& area,nav::Point ball) {
    return ball.x>=area.x*32 && ball.x<area.endX()*32 &&
           ball.z>=area.y*32 && ball.z<area.endY()*32;
}

// Read only the active entries. Never cache a villager across updates.
template<class ReadPosition>
bool clearOfVillagers(const acnl_outdoor::Placement& area,unsigned count,ReadPosition read) {
    for (unsigned i=0;i<count;++i) {
        nav::Point position{};
        if (read(i,position) && nav::touches(position,area)) return false;
    }
    return true;
}

// FtrUnits::GetNum uses the footprint table, not the number of
// candidate anchors inspected by FindPlace. Shape 1 spans two cells.
inline unsigned footprintCells(uint8_t shapeByte) {
    constexpr uint8_t cells[]={1,2,4,6,9};
    const unsigned shape=shapeByte&15;
    return shape<5 ? cells[shape] : 0;
}

// Convert the game's anchor to the registry's minimum corner. Do this
// again after every turn. Even square items can have off-center anchors.
inline bool footprint(uint32_t item,uint8_t shapeByte,int ax,int az,uint8_t turn,
                      int playerX,int playerZ,acnl_outdoor::Placement& out) {
    if (turn>3 || ax<0 || az<0 || ax>65535 || az>65535) return false;
    const unsigned shape=shapeByte&15;
    if (!footprintCells(shapeByte)) return false;
    constexpr uint8_t widths[]={1,2,2,3,3};
    constexpr uint8_t heights[]={1,1,2,2,3};
    if (shape==1) {
        if (turn==2) --ax;
        if (turn==1) --az;
    } else if (shape==3) {
        if (turn!=1) --ax;
        if (turn!=0) --az;
    } else if (shape==4) {
        --ax;
        --az;
    }
    if (ax<0 || az<0) return false;
    acnl_outdoor::Placement p{item,uint16_t(ax),uint16_t(az),widths[shape],heights[shape],turn};
    if (p.endX()>65535 || p.endY()>65535 || p.covers(playerX,playerZ)) return false;
    out=p;
    return true;
}

// Rotate a displacement from town coordinates back into the parent
// model's local XZ axes. Keep the native attachment height unchanged.
inline void localShift(int turn,int& x,int& z) {
    for (int i=0;i<turn;++i) {
        const int old=x;
        x=-z;
        z=old;
    }
}

// Rotate a child centre along the quarter circle between two valid
// tabletop positions. Indoor model matrices follow linear interpolation
// between sine values spaced 0x100 yaw units apart (sin(k*pi/128)).
inline float quarterSin(unsigned arc) {
    static constexpr float samples[]={
        0.0000000000f,0.0245412285f,0.0490676743f,0.0735645636f,0.0980171403f,
        0.1224106752f,0.1467304745f,0.1709618888f,0.1950903220f,0.2191012402f,
        0.2429801799f,0.2667127575f,0.2902846773f,0.3136817404f,0.3368898534f,
        0.3598950365f,0.3826834324f,0.4052413140f,0.4275550934f,0.4496113297f,
        0.4713967368f,0.4928981922f,0.5141027442f,0.5349976199f,0.5555702330f,
        0.5758081914f,0.5956993045f,0.6152315906f,0.6343932842f,0.6531728430f,
        0.6715589548f,0.6895405447f,0.7071067812f,0.7242470830f,0.7409511254f,
        0.7572088465f,0.7730104534f,0.7883464276f,0.8032075315f,0.8175848132f,
        0.8314696123f,0.8448535652f,0.8577286100f,0.8700869911f,0.8819212643f,
        0.8932243012f,0.9039892931f,0.9142097557f,0.9238795325f,0.9329927988f,
        0.9415440652f,0.9495281806f,0.9569403357f,0.9637760658f,0.9700312532f,
        0.9757021300f,0.9807852804f,0.9852776424f,0.9891765100f,0.9924795346f,
        0.9951847267f,0.9972904567f,0.9987954562f,0.9996988187f,1.0000000000f,
    };
    if (arc>=0x4000) return 1.f;
    const unsigned index=arc>>8;
    const float fraction=(arc&255)/256.f;
    return samples[index]+fraction*(samples[index+1]-samples[index]);
}
inline void topTurnOffset(int dx,int dz,int delta,unsigned arc,float& x,float& z) {
    if (!dx && !dz) return;
    const float sine=quarterSin(arc), cosine=quarterSin(0x4000-arc);
    const float along=(1.f+sine-cosine)*.5f;
    const float across=(sine+cosine-1.f)*.5f*delta;
    x+=along*dx-across*dz;
    z+=along*dz+across*dx;
}

// Both rectangular footprints can rebase to the opposite pivot as
// the player approaches. The render centre must still match the cells.
inline bool hasEndPivot(const acnl_outdoor::Placement& cells) {
    return (cells.width==2 && cells.height==1) || (cells.width==3 && cells.height==2);
}
inline bool farEnd(const acnl_outdoor::Placement& cells,float x,float z,int cx,int cz) {
    if (!hasEndPivot(cells) ||
        cx!=cells.centerX()*100 || cz!=cells.centerZ()*100) return false;
    const int dx=cells.quarterTurns&1 ? 0 : 16, dz=16-dx;
    return (x==cells.centerX()+dx && z==cells.centerZ()+dz) ||
           (x==cells.centerX()-dx && z==cells.centerZ()-dz);
}

inline bool slideOrigin(const acnl_outdoor::Placement& cells,int ax,int az,float x,float z) {
    if (!cells.covers(ax,az)) return false;
    // The sandbox rotates around the corner of its central tile.
    if (cells.width==3 && cells.height==2) {
        const unsigned r=cells.quarterTurns;
        return r<4 && x==32*(ax+int(r==1 || r==2)) && z==32*(az+int(r<2));
    }
    return (x==cells.centerX() && z==cells.centerZ()) ||
           (x==ax*32+16 && z==az*32+16);
}

// The canonical pivot lies half a cell from the centre. For a mirrored
// pivot, the canonical one travels a full cell around the live pivot.
// Convert back to the factory anchor only after that translation.
inline bool turnAnchor(const acnl_outdoor::Placement& p,unsigned next,
                       float px,float pz,int& x,int& z) {
    const bool pair=p.width==2 && p.height==1;
    const bool large=p.width==3 && p.height==2;
    if (!pair && !large) return true;
    const unsigned r=p.quarterTurns;
    if (next>3 || r>3 || !p.covers(x,z)) return false;
    const int dx[]={-1,0,1,0}, dz[]={0,1,0,-1};
    const int cx=p.centerX(), cz=p.centerZ();
    const int ax=cx+16*dx[r], az=cz+16*dz[r];
    if (ax!=32*x+(pair ? 16 : 32*int(r==1 || r==2)) ||
        az!=32*z+(pair ? 16 : 32*int(r<2))) return false;
    if (px!=ax || pz!=az) {
        if (px!=cx-16*dx[r] || pz!=cz-16*dz[r]) return false;
        x+=dx[next]-dx[r];
        z+=dz[next]-dz[r];
    }
    if (large) {
        x+=int(r==1 || r==2)-int(next==1 || next==2);
        z+=int(r<2)-int(next<2);
    }
    return true;
}

// Test the bounding rectangle swept by the old and new cells. Allow
// the actor's own footprint, but reject a player or another displayed item.
template<size_t N,class Level>
bool reserveTurn(acnl_outdoor::Registry<N>& grid,size_t index,
                 const acnl_outdoor::Placement& target,int px,int pz,
                 const acnl_outdoor::Map& field,Level level) {
    const auto old=grid.get(index);
    if (!old || old->item!=target.item || old->width!=target.width || old->height!=target.height)
        return false;
    const auto sweep=nav::sweep(*old,target);
    if (!sweep.width || sweep.endX()>field.width || sweep.endY()>field.height ||
        sweep.width>3 || sweep.height>3) return false;
    if (sweep.covers(px,pz) || !level(sweep)) return false;
    auto check=grid;
    check.remove(index);
    size_t slot=N;
    using acnl_outdoor::Result;
    return check.place(sweep,field,slot)==Result::ok &&
           grid.move(index,target.x,target.y,target.quarterTurns,field)==Result::ok;
}

// Search anchors whose rectangle still contains the selected front cell.
// An off-center anchor can otherwise put a wide item over the player.
template<class Accept>
bool findAnchor(uint32_t item,uint8_t shape,int x,int z,uint8_t rotation,
                int px,int pz,Accept accept,int& ax,int& az) {
    const int offsets[][2]={{0,0},{0,-1},{1,0},{0,1},{-1,0},{-1,-1},{1,-1},{1,1},{-1,1}};
    for (const auto& offset:offsets) {
        if (!(shape&15) && (offset[0] || offset[1])) break;
        const int tx=x+offset[0],tz=z+offset[1];
        acnl_outdoor::Placement bounds{};
        if (!footprint(item,shape,tx,tz,rotation,px,pz,bounds) ||
            !bounds.covers(x,z) || !accept(bounds)) continue;
        ax=tx;
        az=tz;
        return true;
    }
    return false;
}

// The native table has four child indices followed by a live count.
// Clearing just the index leaves the fifth placement without updates.
inline unsigned childCount(const uint32_t* links) {
    unsigned count=0;
    for (unsigned k=0;k<4;++k) count+=links[k]!=~0u;
    return count;
}

inline void removeChild(uint32_t* links,uint32_t& count,unsigned child) {
    if (child>=38) return;
    for (unsigned k=0;k<4;++k)
        if (links[k]==child) links[k]=~0u;
    // The native destructor can already have removed the index.
    count=childCount(links);
}

// A late restore can leave a one-way attachment. Fill a vacant link
// only if the child still points at this table. Never evict a sibling.
inline bool linkChild(uint32_t* links,uint32_t& count,unsigned parent,unsigned child,unsigned reported) {
    if (parent>=38 || child>=38 || child==parent || parent!=reported) return false;
    unsigned empty=4;
    for (unsigned i=0;i<4;++i) {
        if (links[i]==child) return true;
        if (links[i]==~0u && empty==4) empty=i;
    }
    if (empty==4) return false;
    links[empty]=child;
    count=childCount(links);
    return true;
}

// Active cells have the same indices as the native request records.
struct Previews {
    acnl_outdoor::Registry<previewSlots> cells;
    uint32_t upper=0;
    bool reserveTop(size_t& index) {
        for (unsigned i=0;i<previewSlots;++i) {
            if (cells.get(i) || (upper&(1u<<i))) continue;
            upper|=1u<<i;
            index=i;
            return true;
        }
        return false;
    }
    void release(unsigned i) {
        if (i>=previewSlots) return;
        upper&=~(1u<<i);
        cells.remove(i);
    }
    bool reserve(unsigned slot,acnl_outdoor::Placement piece,const acnl_outdoor::Map& map,size_t& index) {
        if(slot>=16 ||
           cells.place(piece,map,index,upper)!=acnl_outdoor::Result::ok) return false;
        return true;
    }
};

// A native throw starts at Y=16 indoors. Lift the origin and cancel
// that displacement over the flight so the target and gravity stay intact.
inline bool liftFlight(float ground,unsigned frames,float& y,float& vy) {
    if(!(ground>=0 && ground<=248) || frames!=20 || y!=16.0f) return false;
    y+=ground;
    vy-=ground/frames;
    return true;
}
}
