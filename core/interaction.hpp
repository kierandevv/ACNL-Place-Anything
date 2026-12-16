#pragma once
#include <stdint.h>

namespace outdoor {
// Labels live in the host catalog only. No item lists or strings on the 3DS.
enum class Family : uint8_t {
    Unknown, Decor, Switch, Trigger, Motor, Opening, Seat, Dresser, Bed,
    Stereo, Instrument, Compass, Metronome, Clock, Effect, Special
};

inline Family family(unsigned kind) {
    switch (kind) {
#define ACNL_CLASS(id, group, label) case id: return Family::group;
#include "families.def"
#undef ACNL_CLASS
    default: return Family::Unknown;
    }
}
// Preserve both light flags and non-table decorations with an effect ID.
inline bool passiveDecoration(unsigned kind,unsigned flags,unsigned effect,bool table=false) {
    return family(kind)==Family::Decor && !(flags&0x30) && (table || !effect);
}
// The generic switch changes a byte on these fires, but neither the
// visible flame nor the ambient loop responds. Do not save a false toggle.
inline bool unhandledFire(unsigned kind,uint16_t id) {
    return kind==2 && (id==0x2C19 || id==0x2C44);
}
inline unsigned poseStates(unsigned kind) {
    const auto group=family(kind);
    return group==Family::Opening ? 4 : group==Family::Metronome ? 5 : 0;
}
}
