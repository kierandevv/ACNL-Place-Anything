#pragma once
#include "interaction.hpp"
#include <stdint.h>

namespace outdoor {
enum class Motion : uint16_t {
    pickup=37, hold=159, pull=160, push=162, left=164, right=165, highSwitch=168
};
// A short grip starts before A is released. The service menus take over
// one update earlier than the ordinary return to idle.
inline bool gripOnPress(unsigned kind) {
    switch (family(kind)) {
    case Family::Stereo:
    case Family::Dresser:
    case Family::Instrument:
    case Family::Decor:
    case Family::Clock:
    case Family::Compass:
        return true;
    case Family::Special:
        // Leave the contact effects alone on A.
        return kind!=53;
    default:
        return false;
    }
}
inline bool disposal(unsigned kind) { return kind==75 || kind==76; }
inline bool fortune(unsigned kind) { return kind==49 || kind==54; }
inline bool consoleGame(unsigned kind) { return kind==79 || kind==80; }
// New Nintendo 3DS opens over two script phases. Wii U uses a single phase.
inline bool consolePhase(unsigned kind,unsigned script,unsigned next) {
    if (kind==79) return (script==3 && next==0) || (script==4 && next==2);
    return kind==80 && script==2 && next<=1;
}
inline bool scripted(unsigned kind) { return kind==56 || kind==83 || kind==84; }
inline bool menuGrip(unsigned kind) {
    return disposal(kind) || fortune(kind) || scripted(kind) || consoleGame(kind) ||
           family(kind)==Family::Dresser || family(kind)==Family::Stereo;
}
inline int gripFrames(unsigned kind) {
    return menuGrip(kind) && kind!=79 ? 6 : 7;
}
enum class Cue { wait, take, cancel };
inline Cue pickupStep(unsigned age,uint8_t action,uint16_t clip,uint32_t frame) {
    if (age>18) return Cue::cancel;
    if (action!=196 || clip!=uint16_t(Motion::pickup))
        return age<=2 ? Cue::wait : Cue::cancel;
    if (frame>12) return Cue::cancel;
    return frame>=6 ? Cue::take : Cue::wait;
}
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
// Cache only item metadata. Recheck the live actor before touching a model.
enum class Visual : uint8_t { None, Lamp, Effect, LitEffect };
inline Visual visualType(uint16_t id,uint8_t kind,uint8_t flags) {
    const bool lit=lampType(id,kind,flags);
    if (family(kind)==Family::Effect) return lit ? Visual::LitEffect : Visual::Effect;
    return lit ? Visual::Lamp : Visual::None;
}
// An actor can start powered before the saved switch is applied.
// Prevent a saved-off lamp from briefly winning nearest-light selection.
inline bool restoringDark(bool pending,unsigned saved) {
    return pending && saved==1;
}
inline bool shadeReady(uint8_t power,uint16_t flags,uint32_t material) {
    return power<=3 && (flags&0x200) && material;
}
struct NearestLamp {
    float x=0,y=0,z=0;
    float distance=256.f*256.f;
    bool found=false;
    void offer(const float* pos,const float* player) {
        const float dx=pos[0]-player[0], dz=pos[2]-player[2];
        const float d=dx*dx+dz*dz;
        if (!(d<distance) || !(pos[1]>=0 && pos[1]<=248)) return;
        distance=d;
        x=pos[0]; y=pos[1]+24; z=pos[2];
        found=true;
    }
};
}
