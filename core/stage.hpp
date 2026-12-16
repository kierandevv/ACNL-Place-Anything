#pragma once
#include <stdint.h>

namespace outdoor {
// EUR WA 1.5 stage::Info and stage::Command use 32-bit game addresses.
struct StageInfo {
    uint32_t count, commands, field, entrances, modules;
};
struct Command {
    uint16_t id, count;
    uint32_t data;
};
static_assert(sizeof(StageInfo)==20 && sizeof(Command)==8, "Stage ABI");
constexpr uint32_t villageInfo=0x88A508, villageList=0xAC2888;
constexpr uint32_t campManager=0xAC2AD0, campModules=0x88B534;
// EUR WA emulator trial. Preserve a contiguous reserve for later services.
constexpr unsigned previewSlots=6;
constexpr unsigned baselineSlots=3;
inline bool roomOnStage(unsigned occupied,uint32_t largest) {
    return occupied<baselineSlots || largest>=96*1024;
}

// RunCommands walks the array synchronously. Keep the native entries and
// split the process list after the outdoor view manager, as in the campground.
inline bool extend(const StageInfo& info,const Command* src,Command (&out)[4]) {
    if (info.count!=2 || info.commands!=0x88B3F0 || info.field ||
        info.entrances!=0x88B400 || info.modules || !src ||
        src[0].id!=2 || src[0].count!=1 || src[0].data!=0x95A8F4 ||
        src[1].id!=0 || src[1].count!=15 || src[1].data!=villageList) return false;
    out[0]=src[0];
    out[1]={0,1,villageList};
    out[2]={0,1,campManager};
    out[3]={0,14,villageList+8};
    return true;
}
}
