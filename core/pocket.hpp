#pragma once
#include "interaction.hpp"
#include <stdint.h>

namespace outdoor {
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
// Keep a shorter tap cutoff so releasing a partial drag cannot toggle a TV.
constexpr unsigned tapLimit=8, grabFrames=18;
struct Hold {
    unsigned ticks=0;
    bool done=false;
    Gesture update(bool held,unsigned relative) {
        if (done) return Gesture::wait;
        if (!held) {
            done=true;
            return ticks<tapLimit ? Gesture::tap : Gesture::cancel;
        }
        if (ticks<grabFrames) return ++ticks==grabFrames ? Gesture::grab : Gesture::wait;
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
// The game advances along that approach by reach minus seven units.
inline bool seatAnchor(Target chair,int px,int pz,float reach,float* out) {
    if (chair.rotation>3 || !(reach>=7 && reach<=32)) return false;
    const int dx[]={0,1,0,-1}, dz[]={1,0,-1,0};
    const int x=dx[chair.rotation],z=dz[chair.rotation];
    if (px!=chair.x+x || pz!=chair.z+z) return false;
    out[0]=chair.x*32+16+x*(reach-7);
    out[2]=chair.z*32+16+z*(reach-7);
    return true;
}
// Only a straight approach stopped at the collision face can request
// a seat. Give native walking contact the first opportunity to take over.
inline bool seatContact(float x,float z,float previousX,float previousZ,uint16_t yaw) {
    if (x!=previousX || z!=previousZ) return false;
    switch (yaw) {
    case 0: return z>=-32 && z<=-30 && x>=-6 && x<=6;
    case 0x4000: return x>=-32 && x<=-30 && z>=-6 && z<=6;
    case 0x8000: return z>=30 && z<=32 && x>=-6 && x<=6;
    case 0xC000: return x>=30 && x<=32 && z>=-6 && z<=6;
    default: return false;
    }
}
// Action 121 advances along the entry angle, then offsets seven units
// along the final facing. The two axes differ for a side approach.
struct SeatEntry {
    uint16_t angle=0;
    uint8_t side=0;
    bool resolve(unsigned kind,unsigned shape,Target chair,int px,int pz,float reach,float* out) {
        if (chair.rotation>3 || !frontChair(kind,shape)) return false;
        chair.rotation=seatFacing(kind,chair,px,pz);
        if (seatAnchor(chair,px,pz,reach,out)) {
            angle=approach(chair.rotation);
            side=0;
            return true;
        }
        if (kind!=19 || shape!=0 || !(reach>=7 && reach<=32)) return false;
        const unsigned entry=seatFacing(20,chair,px,pz);
        if (entry>3 || !((entry^chair.rotation)&1)) return false;
        const int dx[]={0,1,0,-1}, dz[]={1,0,-1,0};
        angle=approach(entry);
        side=((entry+3)&3)==chair.rotation ? 1 : 2;
        out[0]=chair.x*32+16+dx[entry]*reach-dx[chair.rotation]*7;
        out[2]=chair.z*32+16+dz[entry]*reach-dz[chair.rotation]*7;
        return true;
    }
};
inline Target front(int x, int z, uint16_t angle) {
    static const int8_t dx[] = {0,1,1,1,1,1,1,0,0,-1,-1,-1,-1,-1,-1,0};
    static const int8_t dz[] = {1,1,1,0,0,-1,-1,-1,-1,-1,-1,0,0,1,1,1};
    const unsigned dir = angle >> 12;
    return {x+dx[dir], z+dz[dir], uint8_t((((dir+2)&15)/4+2)&3)};
}
}
