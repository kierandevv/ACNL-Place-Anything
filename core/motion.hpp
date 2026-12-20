#pragma once
#include "pocket.hpp"
#include "placement.hpp"
#include <stdint.h>

namespace outdoor {
enum class Motion : uint16_t {
    reaction=619, pickup=37, hold=159, pullBegin=160, pull=161, pushBegin=162, push=163, left=164, right=165,
    pickupTop=166, pickupFar=167, wallUse=168, pickupWall=169, pickupLowWall=170
};
// EUR WA action 100/102 lasts six updates before entering 101/103.
constexpr unsigned windupFrames=6, slideFrames=25;

// R1076 measured a TV carried on a table. Two stationary updates,
// twenty intermediate positions (fractions of one tile in Q0.16),
// then exact arrival. Push and pull have different acceleration.
constexpr unsigned surfaceArrival=23;
static_assert(surfaceArrival<=slideFrames,"finish before the grip is released");
inline float surfaceProgress(unsigned frame,bool pull) {
    constexpr static uint16_t path[2][surfaceArrival-3]={
        {746,3090,7193,12336,17685,23226,28780,33988,38571,42524,
         46139,49584,52752,55494,57907,60089,61999,63518,64626,65305},
        {1791,5554,9669,14436,19276,24257,29404,33912,37956,41956,
         45830,49285,52369,55074,57417,59411,61074,62615,64055,65120}
    };
    if (frame<3) return 0;
    if (frame>=surfaceArrival) return 1;
    return path[pull][frame-3]*(1.f/65536);
}
inline uint16_t slideYaw(int dx,int dz,bool pull) {
    const unsigned yaw=dx>0 ? 0x4000 : dx<0 ? 0xC000 : dz>0 ? 0 : 0x8000;
    return uint16_t(pull ? yaw^0x8000 : yaw);
}
// The tape liner's roller lies a quarter turn from the class 43 axis.
// A pull reverses travel while preserving the player's grip direction.
inline int wheelRate(unsigned kind,uint16_t yaw,uint16_t facing,bool pull) {
    if (kind==44) yaw=uint16_t(yaw+0x4000);
    else if (kind!=43) return 0;
    const uint16_t travel=facing^(pull ? 0x8000 : 0);
    if (travel==yaw) return 1;
    return (travel^yaw)==0x8000 ? -1 : 0;
}
inline bool wheelSound(unsigned kind,int rate) {
    // The liner plays the tape effect only when feeding forward.
    return kind==43 ? rate!=0 : kind==44 && rate>0;
}
// Indoor action 104 selects by the side the player reaches across.
// Left stick input plays 165 and subtracts a quarter turn from actor yaw.
// Right stick input plays 164 and adds a quarter turn.
inline int turnDelta(bool stickLeft) { return stickLeft ? -1 : 1; }
inline Motion turnClip(bool stickLeft) { return stickLeft ? Motion::right : Motion::left; }
constexpr unsigned turnFrames=24;
// ModuleIndoor imports different morph durations for slides and turns.
inline unsigned moveBlend(Motion clip) {
    switch (clip) {
    case Motion::pullBegin: case Motion::pull:
    case Motion::pushBegin: case Motion::push: return 3;
    case Motion::left: case Motion::right: return 8;
    default: return 0;
    }
}
inline bool turnPose(unsigned remaining,uint8_t action,uint16_t clip) {
    return (remaining==turnFrames-1 || remaining==turnFrames/2-1) && action==196 &&
           (clip==uint16_t(Motion::left) || clip==uint16_t(Motion::right));
}
struct Drag {
    unsigned tick;
    bool pull;
    float x,z;
    bool active() const { return tick!=0; }
    bool moving() const { return tick>windupFrames; }
    bool finished() const { return tick>windupFrames+slideFrames; }
    // The clip's signed local Z is forward on push and backward on pull.
    // Retreat points from the furniture to the player.
    void followStep(float* listener,const Retreat& step,float offset) const {
        if (!(offset>=-32.f && offset<=32.f)) return;
        listener[0]-=step.dx*offset;
        listener[2]-=step.dz*offset;
    }
    Motion clip(bool tabletop=false) const {
        if (moving() && tabletop) return Motion::hold;
        if (moving()) return pull ? Motion::pull : Motion::push;
        return pull ? Motion::pullBegin : Motion::pushBegin;
    }
};
// A short grip starts before A is released. The service menus take over
// one update earlier than the ordinary return to idle.
inline bool gripOnPress(unsigned kind,bool upper=false) {
    switch (family(kind)) {
    // Ordinary floor switches use the same reach as a grip. The high
    // switch is a separate indoor target, never inferred from a state change.
    case Family::Seat:
    case Family::Bed:
    case Family::Switch:
    case Family::Trigger:
    case Family::Motor:
    case Family::Opening:
    case Family::Effect:
    case Family::Metronome:
    case Family::Stereo:
    case Family::Dresser:
    case Family::Instrument:
    case Family::Decor:
    case Family::Clock:
    case Family::Compass:
        return true;
    case Family::Special:
        // On the floor the player walks through a contact effect.
        // On a table the support still gets the normal short reach.
        return kind!=53 || upper;
    default:
        return false;
    }
}
inline bool disposal(unsigned kind) { return kind==75 || kind==76; }
inline bool fortune(unsigned kind) { return kind==49 || kind==54; }
inline bool bellpoint(unsigned kind) { return kind==56; }
inline bool consoleGame(unsigned kind) { return kind==79 || kind==80; }
inline bool scripted(unsigned kind) { return bellpoint(kind) || kind==83 || kind==84; }
// The two motorised bins ignore new taps until their own clip resets.
inline bool compacting(unsigned kind,unsigned state) { return kind==76 && state==2; }
// Scripted dialogue starts at the input poll between service updates.
// Keep a fallback for frames where the game skips the input reader.
inline unsigned serviceCueDelay(unsigned kind) {
    if (disposal(kind) || scripted(kind)) return 2;
    return consoleGame(kind) || fortune(kind) ? 1 : 0;
}
// New Nintendo 3DS opens over two script phases. Wii U uses a single phase.
inline bool consolePhase(unsigned kind,unsigned script,unsigned next) {
    if (kind==79) return (script==3 && next==0) || (script==4 && next==2);
    return kind==80 && script==2 && next<=1;
}
// These services take over on the first idle update after release.
// A tap can last through the poll before the sustained grab starts.
inline bool releaseMenu(unsigned kind) {
    return disposal(kind) || fortune(kind) || scripted(kind) ||
           consoleGame(kind) || family(kind)==Family::Stereo;
}
inline bool menuGrip(unsigned kind) {
    return releaseMenu(kind) || family(kind)==Family::Dresser;
}
// ModuleFtr's two switch callbacks warm the player's hands only
// at the tiki torch, campfire and bonfire. The fireplace is separate.
inline bool warmsHands(uint16_t item) {
    return item==0x2B36 || item==0x2C19 || item==0x2C1A;
}
inline bool reactsToTrigger(uint16_t item) { return item==0x2B22; }
// Indoor furniture cannot start a new reach on the first two idle
// updates after the bell. Other interactions keep their normal input.
struct ReactionEnd {
    unsigned remaining=0;
    bool busy() const { return remaining!=0; }
    void update(unsigned action,uint16_t clip) {
        if (action==196 && clip==uint16_t(Motion::reaction)) remaining=3;
        else if (action==6 && remaining) --remaining;
        else remaining=0;
    }
};
// Action 98 slides sideways toward the centre of the contact cell.
// A multi-cell actor or tabletop child need not share that pivot.
inline bool floorReach(unsigned kind,unsigned shape) {
    if (shape>4) return false;
    switch (family(kind)) {
    case Family::Trigger: return kind==3 || kind==4;
    case Family::Switch: case Family::Motor: case Family::Opening:
    case Family::Effect: case Family::Metronome: case Family::Instrument:
    case Family::Clock: case Family::Compass: case Family::Decor: return true;
    default: return false;
    }
}
// The actor pivot can swap ends on a two-tile model. Reach the
// nearest point between the outer tile centres of the rotated footprint.
inline float contactDelta(float pos,unsigned first,unsigned end) {
    const float low=first*32+16,high=end*32-16;
    if (pos<low) return low-pos;
    if (pos>high) return high-pos;
    return 0;
}
// Rooms create floor actors in block order, then row order within
// each 16x16 block. Freeze the starting order across moves and streaming.
// New Display actions take priority until the next room entry.
template<unsigned N> struct ReachOrder {
    static_assert(N>0 && N<0x8000,"display ranks must fit above field keys");
    uint16_t rank[N];
    template<class Record> void enter(const Record (&pieces)[N]) {
        for (unsigned i=0;i<N;++i) {
            const unsigned x=pieces[i].x, z=pieces[i].z;
            rank[i]=uint16_t(((z&0x70)<<8) | ((x&0xF0)<<4) | ((z&15)<<4) | (x&15));
        }
    }
    void display(unsigned slot) {
        const unsigned previous=rank[slot];
        // Only compress live Display ranks. Never shift a field key.
        for (auto& n:rank) if (n>=0x8000 && n>previous) --n;
        rank[slot]=0xFFFF;
    }
    bool newer(unsigned a,unsigned b) const { return rank[a]>rank[b]; }
};

// Test the two neighbouring axes in order of angular distance. The
// lateral limit prevents a player at a tile corner reaching across it.
inline uint16_t reachAxis(uint16_t yaw,bool alternate=false) {
    const uint16_t nearest=(yaw+0x2000)&0xC000;
    if (!alternate) return nearest;
    return uint16_t(nearest+(int16_t(yaw-nearest)<0 ? -0x4000 : 0x4000));
}
inline bool reachFacing(uint16_t yaw,uint16_t axis) {
    const int delta=int16_t(yaw-axis);
    return delta>=-0x2AAA && delta<=0x2AAA;
}
struct ReachDelta {
    float side,depth;
};
inline ReachDelta reachDelta(const acnl_outdoor::Placement& area,float x,float z,uint16_t axis) {
    const float dx=contactDelta(x,area.x,area.endX());
    const float dz=contactDelta(z,area.y,area.endY());
    const bool across=(axis&0x4000)!=0;
    return {across ? dz : dx,(across ? dx : dz)*(axis&0x8000 ? -1.f : 1.f)};
}
// Hitting the reach envelope does not guarantee a switch. A small
// gap can play the reach without firing the actor's tap callback.
enum class Approach { outside, reach, use };
inline Approach approachAt(float side,float depth) {
    if (!(side>=-14.f && side<=14.f && depth>0 && depth<=32.f)) return Approach::outside;
    const float gap=depth-31.f;
    if (gap<=0 || side*side+gap*gap<=0.1f) return Approach::use;
    return Approach::reach;
}
// Only an established grip may follow a small displacement beyond the
// initial contact envelope. Never use this to acquire a new target.
inline bool followReach(ReachDelta delta) {
    return delta.side>=-15.f && delta.side<=15.f && delta.depth>=30.f && delta.depth<=33.f;
}
inline bool smallReachStep(ReachDelta delta,unsigned tick) {
    const float left=float(tick<10 ? 10-tick : 1);
    const float gap=delta.depth-31.f;
    return delta.side*delta.side+gap*gap<=.001f*left*left;
}
inline bool reachContact(ReachDelta delta,bool small,uint16_t yaw,uint16_t axis) {
    return delta.side>=-14.f && delta.side<=14.f && (delta.depth<=31.f || small)
        && reachFacing(yaw,axis);
}
inline float reachShift(float lateral,unsigned tick) {
    if (!lateral || tick>=13 || !(lateral>-16.f && lateral<16.f)) return 0;
    // At the end of interpolation the player settles only when the
    // squared residual is small enough. Large offsets need a 13th step.
    if (tick>=10 && lateral*lateral<0.001f) return lateral;
    const float span=16.f*float(tick<10 ? 10-tick : 1);
    return 14.f*lateral/__builtin_sqrtf(span*span+lateral*lateral);
}
inline int gripFrames(unsigned kind) {
    // Dialogue and playlist entry finish the reach one update before
    // a plain tap. Drawers sustain the hand pose during the transition.
    if (menuGrip(kind) && family(kind)!=Family::Dresser)
        return 5;
    return 6;
}
// The first two standing updates turn at least 512 angle units. The
// drawer then finishes the remaining arc over its opening hand pose.
inline uint16_t serviceYaw(uint16_t yaw,uint16_t target,unsigned age,unsigned steps) {
    const int delta=int16_t(target-yaw);
    if (age>2 && steps) {
        if (age>=steps+2) return target;
        return uint16_t(yaw+delta/int(steps+3-age));
    }
    if (delta>=-512 && delta<=512) return target;
    const int step=delta/4;
    return uint16_t(yaw+(delta>0 ? (step<512 ? 512 : step) : (step>-512 ? -512 : step)));
}
// The standing action settles on a quarter-unit position. Drawers
// take over after its first two steps and approach the contact line.
// Keep the final lateral coordinate until the native talk step ends.
inline unsigned drawerSteps(unsigned kind) {
    return kind==23 ? 4 : kind==24 ? 7 : kind==25 ? 5 : 0;
}
inline unsigned serviceDuration(unsigned steps) {
    return steps==7 ? 12 : steps ? 10 : 9;
}
// Like the ten-step reach, the drawer chooses once at the start of
// its own movement. Do not change interpolation near the destination.
inline bool linearDrawer(float delta,unsigned steps) {
    return steps && delta*delta<=.001f*float(steps*steps);
}
inline float serviceLateral(float current,float target,unsigned age,unsigned steps,bool linear=false) {
    if (!age || age>serviceDuration(steps)) return current;
    if (linear && steps && age>2) {
        if (age>=steps+2) return target;
        return current+(target-current)/float(steps+3-age);
    }
    if (steps && age>2)
        return current+reachShift(target-current,7-steps+age);
    const float grid=int(current*4)*0.25f;
    return current+(grid-current)/float(10-age);
}
// ticks excludes the initial A press. The standing handoff follows
// at least two reach updates and cannot advance beyond the last pose.
inline unsigned drawerReachFrame(unsigned ticks) {
    if (!ticks) return 4;
    return ticks>=grabFrames-3 ? grabFrames : ticks+3;
}
struct DrawerMotion {
    uint16_t clip;
    unsigned frames;
};
// The opening duration also sets the storage request time. Starting
// earlier fades the drawer sound before the hand reaches its hold pose.
inline DrawerMotion drawerMotion(unsigned kind) {
    switch (kind) {
    case 23: return {179,10};
    case 24: return {181,16};
    case 25: return {183,11};
    case 26: return {159,21};
    default: return {};
    }
}
// Keep the timeout if the model never sends its open state.
inline unsigned settledFrames(unsigned frames,unsigned age) {
    return age<frames ? age+1 : frames;
}
inline unsigned storageRequestAge(DrawerMotion motion) {
    return motion.frames+(motion.clip==183);
}
// ModuleIndoor updates the facing on each pickup tick. Turn on the
// shortest arc and stop exactly on the target, including across yaw zero.
constexpr int pickupDivisor=9, pickupMinimum=256;
// Reference for host tests. The game performs the step in TurnTo.
inline uint16_t pickupYaw(uint16_t current,uint16_t target) {
    const int delta=int16_t(target-current);
    const int distance=delta<0 ? -delta : delta;
    if (distance<=pickupMinimum) return target;
    const int step=distance/pickupDivisor;
    const int turn=step<pickupMinimum ? pickupMinimum : step;
    return uint16_t(current+(delta<0 ? -turn : turn));
}
enum class Cue { wait, take, cancel };
inline Motion pickupClip(bool top,bool far=false) {
    return !top ? Motion::pickup : far ? Motion::pickupFar : Motion::pickupTop;
}

inline bool lowMount(Motion clip) {
    return clip==Motion::pickupLowWall;
}

inline Cue pickupStep(unsigned age,uint8_t action,uint16_t clip,uint32_t frame,Motion expected=Motion::pickup) {
    if (age>18) return Cue::cancel;
    if (action!=196 || clip!=uint16_t(expected))
        return age<=2 ? Cue::wait : Cue::cancel;
    if (frame>6) return Cue::cancel;
    // The first live tabletop shrink handle coincides with player frame 4.
    return expected!=Motion::pickup && !lowMount(expected) && frame<4 ? Cue::wait : Cue::take;
}
// ModuleIndoor tests animation frame 20 for the floor and 22 for a
// tabletop. Arm only after the actual inventory transfer succeeds.
struct PocketSound {
    uint32_t player=0;
    Motion expected=Motion::pickup;
    bool due(uint32_t current,uint8_t action,uint16_t clip,unsigned frame) {
        if (!player) return false;
        const bool same=player==current && action==196 && clip==uint16_t(expected);
        // This update runs after the player counter advances. The next
        // sample sees 21/23 just like the native pickup action.
        // High wall pickup uses floor timing. Low wall pickup uses the
        // tabletop timing even though its inventory transfer is earlier.
        const unsigned contact=(expected==Motion::pickup || expected==Motion::pickupWall) ? 21 : 23;
        if (same && frame<contact) return false;
        player=0;
        return same && frame==contact;
    }
};

inline bool motionReady(Motion motion,uint16_t banks,uint32_t clip,uint32_t idle) {
    const unsigned id=static_cast<unsigned>(motion);
    return (banks&1) && (id<=159 || (banks&2)) && clip && idle && clip!=idle;
}
// The exposure of the nearest switched lamp is bounded by the native
// point-light falloff. Use squared ground distance and avoid sqrt per frame.
inline bool lampType(uint16_t id,uint8_t kind,uint8_t flags) {
    return (kind==1 && (flags&0x30) && id!=0x2A14) ||
           (family(kind)==Family::Effect && (flags&0x20));
}
// A slot is a hint only. Streaming can move or replace actors between
// callbacks. Check the live table before dereferencing any cached actor.
inline bool visualRegistered(const uint32_t* entries,uint32_t actor,uint8_t& slot) {
    if (!actor) return false;
    if (slot<38 && entries[slot]==actor) return true;
    for (unsigned i=0;i<38;++i) if (entries[i]==actor) {
        slot=uint8_t(i);
        return true;
    }
    slot=38;
    return false;
}

enum class Visual : uint8_t { None, Lamp, Effect, LitEffect };
inline bool emitsLight(Visual mode) {
    return mode==Visual::Lamp || mode==Visual::LitEffect;
}
inline Visual visualType(uint16_t id,uint8_t kind,uint8_t flags) {
    const bool lit=lampType(id,kind,flags);
    if (family(kind)==Family::Effect) return lit ? Visual::LitEffect : Visual::Effect;
    return lit ? Visual::Lamp : Visual::None;
}
// A stationary restore owns its model once the first transform arrives.
// A new Display is still in flight. Interaction keeps the full warm-up.
enum class ActorUse { Interaction, Reach, Restore };
constexpr unsigned requiredMatrices(ActorUse use,bool thrown) {
    return !thrown && use!=ActorUse::Interaction ? 1u : 30u;
}

// An actor can start powered before the saved switch is applied.
// Prevent a saved-off lamp from briefly winning nearest-light selection.
inline bool restoringDark(bool pending,unsigned saved) {
    return pending && saved==1;
}
inline bool shadeReady(uint8_t power,uint16_t flags,uint32_t material) {
    return power<=3 && (flags&0x200) && material;
}
// Town clock minutes. Preserve the colour ratios of mixed lights and
// the original night peak. Ramp through dawn and dusk without a hard cut.
inline float lampCeiling(unsigned hour,unsigned minute) {
    if (hour>=24 || minute>=60) return 1.f;
    const unsigned t=60*hour+minute;
    if (t<=300 || t>=1140) return 1.f;
    if (t<480) return 1.f-(t-300)*(0.5f/180.f);
    if (t>960) return .5f+(t-960)*(0.5f/180.f);
    return .5f;
}
// Partition by the widest clear band through the middle of the layout.
// Include switched-off models so toggling a lamp cannot move the boundary.
// Keep only the current scan's positions and slot IDs, never game pointers.
struct LampGroups {
    struct Entry {
        float pos[3], lift;
        uint32_t slot;
        bool on, coloured;
        float tint[3];
    } entries[32];
    unsigned count=0;
    float low[2]{}, high[2]{};
    uint32_t powered=0;

    void add(unsigned slot,const float* pos,float lift,bool on,const float* player,const float* tint) {
        const float dx=pos[0]-player[0], dz=pos[2]-player[2];
        if (count>=32 || slot>=32 || !(dx*dx+dz*dz<256.f*256.f) ||
            !(pos[1]>=0 && pos[1]<=248)) return;
        for (unsigned k=0;k<2;++k) {
            const float v=pos[2*k];
            if (!count || v<low[k]) low[k]=v;
            if (!count || v>high[k]) high[k]=v;
        }
        if (!count) powered=0;
        if (on) powered|=1u<<slot;
        auto& e=entries[count++];
        for (unsigned i=0;i<3;++i) e.pos[i]=pos[i];
        e.lift=lift; e.slot=slot; e.on=on; e.coloured=tint!=nullptr;
        if (tint) for (unsigned i=0;i<3;++i) e.tint[i]=tint[i];
    }

    // With no useful spatial boundary, keep two distinct native tints
    // separate. Otherwise switch order can move a coloured pool onto
    // a white lamp. A third tint falls back to the nearest anchors.
    uint32_t byTint(uint32_t first,uint32_t second) const {
        const float* a=nullptr;
        const float* b=nullptr;
        uint32_t other=0;
        const auto same=[](const float* x,const float* y) {
            return x[0]==y[0] && x[1]==y[1] && x[2]==y[2];
        };
        for (unsigned i=0;i<count;++i) {
            const auto& e=entries[i];
            if (!e.on) continue;
            if (!e.coloured) return 0;
            if (!a) a=e.tint;
            else if (!same(a,e.tint)) {
                if (!b) b=e.tint;
                else if (!same(b,e.tint)) return 0;
                other|=1u<<e.slot;
            }
        }
        if (!other) return 0;
        const uint32_t base=powered & ~other;
        if (second & powered) return second & other ? other : base;
        return first & other ? base : other;
    }

    // A pair fits without clustering. Keep the same process through moves
    // and removals so a surviving light never duplicates a fading source.
    uint32_t split(uint32_t first=0,uint32_t second=0) const {
        if (!count) return 0;
        if (count==1) return second & (1u<<entries[0].slot);
        if (count==2) {
            const auto& a=entries[0];
            const auto& b=entries[1];
            const uint32_t x=1u<<a.slot, y=1u<<b.slot;
            if (second&x) return x;
            if (second&y) return y;
            if (first&x) return y;
            if (first&y) return x;
            if (a.pos[0]!=b.pos[0]) return a.pos[0]>b.pos[0] ? x : y;
            if (a.pos[2]!=b.pos[2]) return a.pos[2]>b.pos[2] ? x : y;
            return x>y ? x : y;
        }
        // Keep surviving anchors when the lit pieces fit on two points.
        // Skip both spatial scans when the remaining entries are dark.
        const uint32_t rest=powered & (powered-1);
        if (!rest) return powered & second;
        const auto independent=[&]() {
            if (powered & second) return powered & second;
            const uint32_t available=powered & ~first;
            return available & (0u-available);
        };
        if (!(rest & (rest-1))) return independent();

        // For larger groups prefer the longer axis on a tie.
        float best=-1, span=0;
        uint32_t result=0;
        for (unsigned k=0;k<2;++k) {
            const float width=high[k]-low[k];
            if (width<96.f) continue;
            const float mid=(low[k]+high[k])*.5f;
            float left=low[k], right=high[k];
            uint32_t mask=0;
            for (unsigned i=0;i<count;++i) {
                const float v=entries[i].pos[2*k];
                if (v>mid) {
                    mask|=1u<<entries[i].slot;
                    if (v<right) right=v;
                } else if (v>left) left=v;
            }
            // A distant unlit piece can create the widest gap. Only
            // consider boundaries with a powered source on each side.
            if (!(powered & mask) || !(powered & ~mask)) continue;
            const float gap=right-left;
            if (gap>best || (gap==best && width>span)) {
                best=gap; span=width; result=mask;
            }
        }
        if (result) return result;
        const uint32_t colours=byTint(first,second);
        return colours ? colours : independent();
    }
};

// A supported wall panel casts from twelve units above a floor light.
inline bool lampHeightMatches(float dy) {
    return dy>=-12.f && dy<=12.f;
}

// A second tap can arrive before a fluorescent lamp has emitted any
// light. Keep the last submitted sample for each overlapping switch.
// No actor pointers survive a scan. Retire unseen slots at its end.
struct LampSamples {
    uint32_t active=0, seen=0;
    float level[32]{};
    uint8_t age[32]{};
    bool mixing=false;

    void retire(unsigned slot) {
        active&=~(1u<<slot);
        if (!active) mixing=false;
    }
    void begin(uint32_t tap,uint32_t fluorescent) {
        seen=0;
        if (tap && (active&~tap)) mixing=true;
        if (tap && (mixing || fluorescent)) {
            const unsigned slot=__builtin_ctz(tap);
            if (!(active&tap)) level[slot]=fluorescent ? 0.f : -1.f;
            age[slot]=0;
            active|=tap;
        }
    }
    float sample(unsigned slot,bool lit,float current) {
        const uint32_t bit=1u<<slot;
        const float target=lit ? 1.f : 0.f;
        const float previous=level[slot]<0.f ? 1.f-target : level[slot];
        if (!(current>=0.f && current<=1.f) || ++age[slot]>36) return target;
        // Five native fade steps can leave 2^-25 on a dark shade.
        // Do not let that invisible remnant claim a light pivot.
        if (current<.000001f) current=0.f;
        if (previous!=target || current!=target) seen|=bit;
        level[slot]=current;
        return previous;
    }
    void finish() {
        active=seen;
        if (!active) mixing=false;
    }
};

// The room holds the old intensity on contact, then fades over five
// updates. The village point normally sweeps its radius over ten instead.
// A tap can also change the colour and pivot of an already active point.
struct LampSwitchFade {
    uint32_t tap=0, source=0;
    unsigned step=0;
    float prior[6]{};
    uint32_t fluorescent=0;
    float submitted=0;
    float pivot[3]{};
    bool shared=false, followPivot=false, separated=false, powering=false;
    float loss=0;

    // A walk can take over partway through a dimmed switch. Restore the
    // remaining intensity over exactly the remaining position steps, even
    // if the fluorescent material reaches full strength before the pivot.
    void finishWalk(float* color,unsigned remaining) {
        if (followPivot || !loss) return;
        if (!remaining) {
            loss=0;
            return;
        }
        loss*=float(remaining)/float(remaining+1);
        const float scale=1.f-loss;
        for (unsigned i=0;i<3;++i) {
            color[i]*=scale;
            color[i+4]*=scale;
        }
    }

    // The point has a 100-unit range. Use the walking handoff limit and
    // allow the 12-unit height difference between a panel and a floor lamp.
    bool overlaps(const float* xyz,float x,float y,float z) const {
        const float dx=x-xyz[0], dy=y-xyz[1], dz=z-xyz[2];
        return lampHeightMatches(dy) && dx*dx+dy*dy+dz*dz<=96.f*96.f;
    }

    // Capture before the new palette and nearest position replace the old ones.
    void capture(uint32_t before,uint32_t after,const float* color,const float* xyz,
                 float x,float y,float z) {
        shared=separated=false;
        if (!before || !after || (before^after)!=tap) return;
        if (!overlaps(xyz,x,y,z)) {
            // Never sweep the point through a dark gap. Keep both
            // endpoints within one panel lift and one stream radius.
            const float dx=x-xyz[0], dz=z-xyz[2];
            if (!lampHeightMatches(y-xyz[1]) || !(dx*dx+dz*dz<=256.f*256.f)) return;
            separated=true;
            powering=(after&tap)!=0;
        }
        shared=followPivot=true;
        for (unsigned i=0;i<3;++i) {
            prior[i]=color[i];
            prior[i+3]=color[i+4];
            pivot[i]=xyz[i];
        }
    }

    // Follow the native material only while this manual startup is active.
    // The shade is submitted one update before the room floor responds.
    bool follows(uint32_t bit) const {
        return fluorescent==bit && (tap ? tap : source)==bit;
    }

    bool apply(uint32_t before,uint32_t after,float* color,float& end,uint8_t& on,
               float shade=1.f,float* xyz=nullptr,bool crossed=false) {
        if (tap || before!=after) loss=0;
        if (tap) {
            shared=shared && xyz && before && after && (before^after)==tap;
            source=(shared || (!before && after==tap) || (!after && before==tap)) ? tap : 0;
            tap=0;
            step=0;
            submitted=0;
            if (!after && !on) source=0;
            if (source && !after) for (unsigned i=0;i<3;++i) {
                prior[i]=color[i];
                prior[i+3]=color[i+4];
            }
        } else if (before!=after || (shared && !xyz)) source=0;
        if (!source) return false;

        float gain;
        if (after && fluorescent==source) {
            gain=submitted;
            submitted=shade>=0.f && shade<=1.f ? shade : 1.f;
            if (gain==1.f || ++step>=36) {
                gain=1.f;
                source=0;
            }
        } else {
            gain=.2f*(after ? step : 5-step);
            if (step==5) source=0;
            else ++step;
        }
        if (shared) {
            // A moving player can change the nearest pivot without
            // changing the set of powered lamps during a delayed start.
            if (separated) {
                if (crossed || !lampHeightMatches(xyz[1]-pivot[1])) {
                    source=0;
                    return false;
                }
                // Two steps for the neighbour and four for the switched
                // lamp, sharing one step at the change of endpoint.
                bool old;
                float scale;
                if (fluorescent && (after&fluorescent)) {
                    // The submitted shade gives one update of warning.
                    old=gain==0.f;
                    scale=old ? (submitted>0.f ? .5f : 1.f) : gain;
                } else {
                    const float power=powering ? gain : 1.f-gain;
                    const bool neighbour=power<.3f;
                    old=powering==neighbour;
                    scale=neighbour ? 1.f-2.5f*power : 1.25f*(power-.2f);
                }
                for (unsigned i=0;i<3;++i) {
                    if (old) xyz[i]=pivot[i];
                    color[i]=scale*(old ? prior[i] : color[i]);
                    color[i+4]=scale*(old ? prior[i+3] : color[i+4]);
                }
                return false;
            }
            if (!overlaps(pivot,xyz[0],xyz[1],xyz[2])) {
                source=0;
                return false;
            }
            // After a walking handoff starts, move() already advances from
            // the last visible position. Applying the flicker gain again
            // would pull the pivot back to the original lamp every update.
            if (crossed) followPivot=false;
            // A point passing between separated lamps can light terrain
            // that is dim at both endpoints. Reduce its intensity only
            // during travel outside the adjacent tile, preserving hue.
            float scale=1.f;
            if (followPivot && gain>0.f && gain<1.f) {
                const float dx=xyz[0]-pivot[0], dz=xyz[2]-pivot[2];
                const float span=dx*dx+dz*dz;
                if (span>32.f*32.f)
                    scale=1.f/(1.f+gain*(1.f-gain)*(span/(32.f*32.f)-1.f));
            }
            if (followPivot) loss=1.f-scale;
            // Blend from the visible state. A switch-off keeps the other
            // lamps lit and follows the ordinary five-step transition.
            for (unsigned i=0;i<3;++i) {
                color[i]=scale*(prior[i]+gain*(color[i]-prior[i]));
                color[i+4]=scale*(prior[i+3]+gain*(color[i+4]-prior[i+3]));
                if (followPivot) xyz[i]=pivot[i]+gain*(xyz[i]-pivot[i]);
            }
            return false;
        }
        if (gain>0.f && gain<1.f) {
            for (unsigned i=0;i<3;++i) {
                color[i]=gain*(after ? color[i] : prior[i]);
                color[i+4]=gain*(after ? color[i+4] : prior[i+3]);
            }
        }
        // The native update adds ten to the radius after this callback.
        on=gain>0.f;
        end=on ? 90.f : 0.f;
        return true;
    }
};

struct NearestLamp {
    float x=0,y=0,z=0;
    float distance=256.f*256.f;
    bool found=false;
    float rgb[3]{};
    uint32_t sources=0, nearest=0;
    const float* listener=nullptr;
    void offer(const float* pos,const float* player,float lift=24.f,const float* tint=nullptr,
               uint32_t source=0) {
        const float dx=pos[0]-player[0], dz=pos[2]-player[2];
        const float d=dx*dx+dz*dz;
        if (!(d<256.f*256.f) || !(pos[1]>=0 && pos[1]<=248)) return;
        // The room sums by colour class. Fade distant contributions towards
        // the stream boundary so another acre cannot tint the whole group.
        if (tint && tint[0]>=0 && tint[0]<=1 && tint[1]>=0 && tint[1]<=1 &&
            tint[2]>=0 && tint[2]<=1) {
            const float w=d<=128.f*128.f ? 1.f : (65536.f-d)*(1.f/49152.f);
            for (unsigned i=0;i<3;++i) rgb[i]+=w*tint[i];
        }
        sources|=source;
        // Only the origin uses the stabilised listener. Keep the real
        // position for source eligibility and colour attenuation.
        float rank=d;
        if (listener) {
            const float xdiff=pos[0]-listener[0], zdiff=pos[2]-listener[1];
            rank=xdiff*xdiff+zdiff*zdiff;
        }
        if (found && !(rank<distance)) return;
        nearest=source;
        distance=rank;
        x=pos[0]; y=pos[1]+lift; z=pos[2];
        found=true;
    }
    void apply(float* color,float ceiling=1.f) const {
        float peak=rgb[0];
        if (rgb[1]>peak) peak=rgb[1];
        if (rgb[2]>peak) peak=rgb[2];
        if (peak<=0) {
            color[0]=0.32f; color[1]=0.235f; color[2]=0.14f;
            color[4]=0.08f; color[5]=0.06f; color[6]=0.04f;
            return;
        }
        // Preserve hue when the room sum exceeds one. Reserve headroom
        // for sunlight and the highlight on the same point light.
        const float scale=peak>ceiling ? .8f*ceiling/peak : .8f;
        for (unsigned i=0;i<3;++i) {
            color[i]=scale*rgb[i];
            color[i+4]=.25f*color[i];
        }
    }
};

// Share exposure only where the two points can illuminate the same
// material. Use the native 100-unit end distance and preserve each hue.
inline float overlapScale(const NearestLamp& a,const NearestLamp& b,float ceiling) {
    if (!a.found || !b.found) return 1.f;
    const float dx=a.x-b.x, dy=a.y-b.y, dz=a.z-b.z;
    const float d=dx*dx+dy*dy+dz*dz;
    if (!(d<10000.f)) return 1.f;
    float first[8], second[8];
    a.apply(first,ceiling);
    b.apply(second,ceiling);
    float peak=0.f;
    for (unsigned i=0;i<3;++i) {
        const float sum=first[i]+second[i];
        if (sum>peak) peak=sum;
    }
    const float limit=.8f*ceiling;
    return peak<=limit ? 1.f : 1.f-(1.f-limit/peak)*(1.f-d*.0001f);
}

// A distant actor entering or leaving must not interrupt a local handoff.
// Read the last applied point directly so a reversal starts where it left off.
struct LampTransition {
    uint32_t sources=0, nearest=0, origin=0;
    unsigned remaining=0;
    float listener[2]{};
    // The native turn shifts the resident sideways by one world unit.
    // Update each axis independently so walking down an aisle still tracks.
    const float* listen(const float* player) {
        for (unsigned k=0;k<2;++k) {
            const float delta=player[2*k]-listener[k];
            if (!sources || delta>2.f || delta< -2.f) listener[k]=player[2*k];
        }
        return listener;
    }
    // Interpolate reciprocal intensity as the shared light crosses
    // between adjacent lamps. Keep the engine's diffuse/specular ratio.
    void blendTrial(float* color,const float* prior,unsigned shared) const {
        const unsigned steps=remaining>shared ? remaining : shared;
        if (!steps) return;
        for (unsigned i=0;i<3;++i) {
            const float a=prior[i], b=color[i];
            if (a>0 && b>0 && a!=b) {
                color[i]=a*b*(steps+1)/(steps*b+a);
                color[i+4]=.25f*color[i];
            }
        }
    }
    void moveTrial(float* xyz,const NearestLamp& lamp,bool fading) {
        // Keep only the slot for routing until native attenuation ends.
        // A rapid restart must reuse the fading point at this pivot.
        const uint32_t previous=nearest;
        // Shared points can change owner as a neighbour switches. Blend
        // only across adjacent pivots at the same height, never across a
        // dark gap. A moving lamp that retains its slot follows its model.
        if (lamp.found && previous && sources!=lamp.sources &&
            (previous!=lamp.nearest || remaining) && xyz[1]==lamp.y) {
            const float dx=lamp.x-xyz[0], dz=lamp.z-xyz[2];
            if (dx*dx+dz*dz<=32.f*32.f) {
                if (previous!=lamp.nearest) { origin=previous; remaining=8; }
                nearest=lamp.nearest;
                sources=lamp.sources;
            }
        }
        move(xyz,lamp);
        if (!lamp.found && fading) nearest=previous;
    }
    // Only the single-point path supplies the previous colour. Hold its
    // position and fade that exact sample before changing distant ends.
    unsigned dim=0;
    static void scalePoint(float* color,float factor) {
        for (unsigned i=0;i<3;++i) {
            color[i]*=factor;
            color[i+4]*=factor;
        }
    }
    bool move(float* xyz,const NearestLamp& lamp,float* prior=nullptr) {
        if (!lamp.found) {
            *this={};
            return false;
        }
        if (nearest!=lamp.nearest) {
            origin=nearest;
            // Both endpoints must have been powered in both updates.
            remaining=(lamp.sources & origin) && (sources & lamp.nearest) ? 12 : 0;
        } else if (remaining && lamp.sources!=sources && !(lamp.sources & origin)) {
            remaining=0;
        }
        if (!remaining && nearest!=lamp.nearest) dim=0;
        nearest=lamp.nearest;
        sources=lamp.sources;
        if (remaining>1) {
            const float dx=lamp.x-xyz[0], dy=lamp.y-xyz[1], dz=lamp.z-xyz[2];
            const float span=dx*dx+dy*dy+dz*dz;
            if (span<=96.f*96.f) {
                if (dim) --dim;
                const float f=1.f/remaining--;
                xyz[0]+=dx*f; xyz[1]+=dy*f; xyz[2]+=dz*f;
                return false;
            }
            // Change all three coordinates only once the old point is dark.
            if (prior && span>96.f*96.f && lampHeightMatches(dy)) {
                if (dim<5) {
                    scalePoint(prior,float(5-dim)/float(6-dim));
                    ++dim;
                    --remaining;
                    return true;
                }
                dim=6;
                remaining=0;
                xyz[0]=lamp.x; xyz[1]=lamp.y; xyz[2]=lamp.z;
                return false;
            }
        }
        if (dim) --dim;
        remaining=0;
        xyz[0]=lamp.x; xyz[1]=lamp.y; xyz[2]=lamp.z;
        return false;
    }
};
}
