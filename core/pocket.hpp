#pragma once
#include "interaction.hpp"
#include <stdint.h>

namespace outdoor {
// Only floor decorations use this ItemIndoor flag to ignore A and grip.
// Upper pieces still use their own reach and slide handling.
inline bool ignoresFloorPress(unsigned kind,bool upper,unsigned indoorFlags) {
    return kind==1 && !upper && (indoorFlags&4);
}
// Wall decorations and clocks ignore a short A press in the house.
inline bool wallSwitch(unsigned kind,unsigned flags) {
    return (kind==1 && (flags&0x30)) || kind==3 || kind==4 || kind==7 ||
           kind==10 || kind==41 || kind==61 || kind==63;
}
// Four dual-use pieces have separate model IDs on a wall. Preserve the
// pocket ID and customization in storage and in the saved layout.
inline uint16_t dualPanel(uint16_t item) {
    switch (item) {
    case 0x3057: case 0x305a: case 0x3067: return 0x2fe3;
    case 0x3064: return 0x2f3c;
    default: return 0;
    }
}
inline uint32_t panelModel(uint32_t item,uint16_t panel) {
    return panel && dualPanel(uint16_t(item))==panel ? item+1 : item;
}
// Native mounting classes use different origins, both sixteen units
// ahead of the actor. Only a matching flat panel can own a mount.
constexpr int supportLift(uint16_t id) {
    return id==0x2fe3 ? 36 : id==0x2f3c ? 32 : 24;
}
struct WallMount {
    uint16_t panel;
    int vertical,forward;
    bool fits(uint16_t base,unsigned baseRotation,unsigned rotation) const {
        return panel && panel==base && baseRotation<4 && rotation==baseRotation;
    }
};
inline WallMount wallMount(unsigned mount,unsigned shape) {
    if ((mount!=4 && mount!=5) || shape>1) return {};
    const int origin=mount==4 ? 80 : 48;
    if (shape==0) return {0x2fe3,supportLift(0x2fe3)-origin,-13};
    return {0x2f3c,supportLift(0x2f3c)-origin,-10};
}
struct Choice {
    uint32_t type, word, file, label, value, sound, action, flags;
};
static_assert(sizeof(Choice)==32, "Unexpected choice layout");

// Action 42 is converted to PutDown with a secondary choice flag by SelectWait.
inline void remap(Choice& c) {
    if ((c.type & 255) != 1) return;
    if (c.label == 22 && c.action == 0) c.action = 42;
    else if (c.label == 49 && c.action == 42) {
        c.label = 15;
        c.action = 0;
    }
}

enum class Gesture { wait, tap, grab, cancel, turnLeft, turnRight, push, pull };
// The indoor MOVE_FTR reach runs for 18 updates before HOLD_WAIT.
// The press hook consumes the first poll. Switches and stereos accept
// release through poll 17. Other menus use the shorter cutoff.
constexpr unsigned tapLimit=8, grabFrames=18;
// A restored actor can be visible before it can safely be moved.
// Count the reach while waiting, but never queue a direction or a tap.
enum class GripGate { wait, ready, cancel };
struct GripWait {
    unsigned age=0;
    GripGate poll(bool held,bool ready) {
        if (!held || ++age>90) return GripGate::cancel;
        return ready ? GripGate::ready : GripGate::wait;
    }
};
// Poll 17 still switches, but the normal reach runs through the
// change to HOLD_WAIT. A warming action replaces it immediately.
inline unsigned reachTail(unsigned ticks,bool warming) {
    if (warming || ticks>=grabFrames) return 0;
    return ticks==grabFrames-2 ? 2 : 1;
}
struct Hold {
    unsigned ticks=0;
    bool done=false;
    unsigned blocked=0;
    void reject(unsigned direction) {
        done=false;
        blocked=direction;
    }
    Gesture update(bool held,unsigned relative,bool fullReach=false) {
        if (done) return Gesture::wait;
        if (!held) {
            done=true;
            return ticks<(fullReach ? grabFrames-1 : tapLimit) ? Gesture::tap : Gesture::cancel;
        }
        if (ticks<grabFrames) return ++ticks==grabFrames ? Gesture::grab : Gesture::wait;
        // Keep the grip on a blocked move. Require a new stick input
        // before asking the game for the same move again.
        if (blocked && relative==blocked) return Gesture::wait;
        blocked=0;
        if (!relative || relative>4) return Gesture::wait;
        done=true;
        // Positive yaw is counterclockwise in map space.
        const Gesture actions[]={Gesture::push,Gesture::turnLeft,Gesture::pull,Gesture::turnRight};
        return actions[relative-1];
    }
};
// Unit vector from the contact tile to the player.
struct Retreat {
    int x=0,z=0,dx=0,dz=0;
    bool start(int ax,int az,int px,int pz) {
        x=px;
        z=pz;
        dx=px-ax;
        dz=pz-az;
        return dx*dx+dz*dz==1;
    }
};
struct Target { int x, z; uint8_t rotation; };
// Decimal class IDs from the EUR WA item table.
inline bool chest(unsigned kind) { return family(kind)==Family::Dresser; }
// Rental, regular, silver and gold variants of the axe and shovel.
inline bool heavyTool(uint16_t id) {
    return (id&0xfffc)==0x334c || (id&0xfffc)==0x3358;
}
inline bool supportMenu(unsigned kind) {
    return chest(kind) || family(kind)==Family::Stereo;
}
// A note is resolved on press. Other tabletop interactions resolve on
// release, after the short reach. A menu cannot receive an instrument note.
enum class SurfaceUse { upper, lower, quiet, strikeLower };
inline SurfaceUse surfaceUse(unsigned base,bool baseSide,unsigned top,bool topSide) {
    const bool menu=baseSide && supportMenu(base);
    if (family(top)==Family::Instrument) {
        if (menu) return SurfaceUse::quiet;
        if (!topSide && baseSide && (base==2 || base==7)) return SurfaceUse::strikeLower;
        return SurfaceUse::upper;
    }
    // Heart and Rupee react to contact only. A goes through to the support.
    if (top==53) return baseSide ? SurfaceUse::lower : SurfaceUse::quiet;
    if (!topSide && !baseSide) return SurfaceUse::quiet;
    return menu || !topSide ? SurfaceUse::lower : SurfaceUse::upper;
}
// ModuleFtr settles opening (2) at open (3) and closing (0) at closed (1).
// Cancel may arrive while the opening clip is still running.
inline int drawerTarget(unsigned state,bool opening) {
    if (opening) return state==1 ? 2 : -1;
    return state==2 || state==3 ? 0 : -1;
}
inline bool frontChair(unsigned kind,unsigned shape) {
    return (shape<=1 && (kind==16 || kind==19 || kind==20)) ||
           (shape==0 && (kind==15 || kind==17 || kind==18));
}
// Zero means the default chair height. Low seats need an explicit
// room parameter so the game can lower the player's model.
inline bool seatHeightAllowed(unsigned kind,unsigned shape,int height) {
    return frontChair(kind,shape) && (height==0 || height==16 ||
        (shape==0 && (kind==19 || kind==20) && height>0 && height<16));
}
constexpr uint16_t captainSeat=0x2E51;
inline bool specialExit(bool special,bool outdoorActor,uint16_t item) {
    return special && !(outdoorActor && item==captainSeat);
}
// Backless stools accept a cardinal approach. For a bench the selected
// half is the seat. Never slide the player to the other end of the item.
inline uint8_t seatFacing(unsigned kind,Target contact,int px,int pz) {
    if (kind!=20 && kind!=15) return contact.rotation;
    uint8_t facing=4;
    if (px==contact.x && pz==contact.z+1) facing=0;
    if (px==contact.x && pz==contact.z-1) facing=2;
    if (pz==contact.z && px==contact.x+1) facing=1;
    if (pz==contact.z && px==contact.x-1) facing=3;
    // The box corner sofa has two adjacent open faces.
    if (kind==15 && facing!=contact.rotation && facing!=((contact.rotation+1)&3)) return 4;
    return facing;
}
// Action 121 takes the approach angle and turns 180 degrees at the seat.
inline uint16_t approach(uint8_t rotation) { return (rotation^2u)<<14; }
// Native walking contact gets ten updates before any fallback request.
struct SeatContact {
    float x=0,z=0;
    uint16_t yaw=0;
    unsigned ticks=0;
    bool update(float px,float pz,uint16_t direction) {
        if (px!=x || pz!=z || direction!=yaw) {
            x=px;
            z=pz;
            yaw=direction;
            ticks=0;
        }
        return ticks<11 && ++ticks==11;
    }
};
// A swivel seat turns in place (174) before checking the exit. Keep
// the occupied actor protected until the player actually leaves it.
inline bool sittingAction(unsigned action) {
    return (action>=121 && action<=127) || action==174;
}
// Only a straight approach stopped at the collision face can request
// a seat. Give native walking contact the first opportunity to take over.
inline bool seatContact(float x,float z,float previousX,float previousZ,uint16_t yaw) {
    if (x!=previousX || z!=previousZ) return false;
    switch (yaw) {
    case 0: return z>=-32 && z<=-30 && x>=-12 && x<=12;
    case 0x4000: return x>=-32 && x<=-30 && z>=-12 && z<=12;
    case 0x8000: return z>=30 && z<=32 && x>=-12 && x<=12;
    case 0xC000: return x>=30 && x<=32 && z>=-12 && z<=12;
    default: return false;
    }
}
// Use the actual contact position for action 121, including lateral offset.
struct SeatEntry {
    uint16_t angle=0;
    uint8_t side=0;
    bool resolve(unsigned kind,unsigned shape,Target chair,int px,int pz) {
        // Class 18 has a console across the front. Its open side uses
        // the native side-entry path, never a forced front sit.
        if (kind==18 || chair.rotation>3 || !frontChair(kind,shape)) return false;
        const unsigned entry=seatFacing(20,chair,px,pz);
        if (entry>3) return false;
        const unsigned facing=seatFacing(kind,chair,px,pz);
        angle=approach(entry);
        side=0;
        if (entry==facing) return true;
        if (kind!=19 || shape!=0 || !((entry^facing)&1)) return false;
        side=((entry+3)&3)==facing ? 1 : 2;
        return true;
    }
};
inline Target front(int x, int z, uint16_t angle) {
    static const int8_t dx[] = {0,1,1,1,1,1,1,0,0,-1,-1,-1,-1,-1,-1,0};
    static const int8_t dz[] = {1,1,1,0,0,-1,-1,-1,-1,-1,-1,0,0,1,1,1};
    const unsigned dir = angle >> 12;
    return {x+dx[dir], z+dz[dir], uint8_t((((dir+2)&15)/4+2)&3)};
}
// Y checks the cell ahead, the player's cell, then the two adjacent
// directions. Apply the radius to the centre of each cell, not the
// movable actor pivot. A negative result of -2 reserves native pickup.
template<class Probe>
int pickupNear(int x,int z,float px,float pz,uint16_t yaw,Probe probe) {
    for (unsigned step=0;step<4;++step) {
        const auto cell=step==1 ? Target{x,z,0} :
            front(x,z,uint16_t(yaw+(step==2 ? 8192 : step==3 ? -8192 : 0)));
        const float dx=cell.x*32+16-px,dz=cell.z*32+16-pz;
        const float squared=dx*dx+dz*dz;
        const int slot=probe(cell.x,cell.z,step,squared);
        if (slot!=-1) return slot;
    }
    return -1;
}
inline bool pickupRange(float squared,bool upper) {
    const float radius=upper ? 49.6f : 48.f;
    return squared<=radius*radius;
}

// The fifth Y probe can only reach the upper layer of the same table.
inline bool pickupAcross(int x,int z,const Target& frontCell,float px,float pz,int& tx,int& tz) {
    tx=2*frontCell.x-x;
    tz=2*frontCell.z-z;
    const float dx=tx*32+16-px,dz=tz*32+16-pz;
    return dx*dx+dz*dz<=81.6f*81.6f;
}

// Bit 3 in ItemIndoor byte 4 restricts use to the furniture's front.
// Use the placement yaw convention so both cells of a wide front work.
inline bool interactionSide(uint8_t flags,uint8_t rotation,uint16_t yaw) {
    return !(flags&8) || front(0,0,yaw).rotation==rotation;
}
inline bool drawerApproach(uint8_t rotation,uint16_t yaw) {
    return interactionSide(8,rotation,yaw);
}

}
