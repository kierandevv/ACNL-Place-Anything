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
constexpr unsigned previewSlots=24;
constexpr unsigned baselineSlots=3;
constexpr uint32_t workBytes=2944, modelBytes=96000;

// EUR BsFtrMgr::WorkPool. The native initializer computes the stride
// and resets the allocation bitmap when given zero blocks.
struct WorkPool {
    uint32_t stride,count,buffer;
    uint8_t bits[7],padding;
    bool bind(uint32_t address) {
        if (!address || (address&31) || stride!=workBytes || buffer || count) return false;
        for (auto byte:bits) if (byte) return false;
        buffer=address;
        count=previewSlots;
        return true;
    }
    void detach(uint32_t address) {
        if (address && buffer==address) *this=WorkPool{};
    }
};
static_assert(sizeof(WorkPool)==20 && previewSlots<=38,"EUR work pool ABI");

// The first model allocator owns a locked stage heap. Later banks borrow
// it, retaining their own allocator object, graphics heaps and model data.
constexpr uint32_t arenaBytes=0x7C000;
constexpr uint32_t bankStride=20, firstAllocator=0x24;
struct ModelArena {
    uint32_t owner=0, heap=0, parent=0;
    unsigned bound=0;
    bool building=false;

    bool start(uint32_t stageHeap) {
        if (building || owner || !stageHeap) return false;
        parent=stageHeap;
        building=true;
        return true;
    }
    bool expects(uint32_t alloc,uint32_t source) const {
        return building && parent==source && alloc>firstAllocator &&
               (!bound || (heap && alloc==owner+firstAllocator+bankStride*bound));
    }
    void attach(uint32_t alloc,uint32_t ptr) {
        if (!bound) { owner=alloc-firstAllocator; heap=ptr; }
        if (++bound==previewSlots) building=false;
    }
    bool ready(uint32_t manager) const {
        return !building && heap && owner==manager && bound==previewSlots;
    }
    // The native finalizer visits every bank. Leave the first heap pointer
    // for it to destroy once. Never clear a different manager's resources.
    template<class HeapAt>
    void detach(uint32_t manager,HeapAt heapAt) {
        if (!owner || owner!=manager) return;
        for (unsigned i=1;i<bound;++i) {
            auto& ptr=heapAt(i);
            if (ptr==heap) ptr=0;
        }
        *this=ModelArena{};
    }
};
// Before asking the game for another model, allow the full original
// allocation for both the new actor and any not yet drawing.
inline bool roomForModel(unsigned pending,uint32_t largest) {
    return pending<previewSlots && largest>=(pending+1)*modelBytes;
}

// BsFtrMgr::WorkPool hands out fixed blocks. The trace index can differ
// from the block index after a pickup or a room transition.
struct ActorLookup {
    uint32_t base=0;
    uint8_t slots[previewSlots]={}; // 1-based, zero means unmapped
    unsigned block(uint32_t actor) const {
        const uint32_t offset=actor-base;
        if (!base || actor<base || offset>=previewSlots*workBytes ||
            offset%workBytes) return previewSlots;
        return offset/workBytes;
    }
    void bind(uint32_t actor,unsigned slot) {
        const auto n=block(actor);
        if (n<previewSlots && slot<previewSlots) slots[n]=uint8_t(slot+1);
    }
    unsigned lookup(uint32_t actor) const {
        const auto n=block(actor);
        return n<previewSlots && slots[n] ? slots[n]-1 : previewSlots;
    }
};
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
