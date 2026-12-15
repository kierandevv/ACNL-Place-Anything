#pragma once
#include <stdint.h>

namespace outdoor {
// Reserve both native sound banks and both TV buffers inside the
// existing offline net heap, leaving at least 1 MiB of headroom.
constexpr uint32_t soundBytes=0x60000;
constexpr uint32_t tvBuffer=0xC800;
inline bool villageSound(uint32_t mask,uint32_t stage,bool offline,uint32_t available) {
    return offline && stage==0 && mask==0x200016 && available>=0x180000;
}
inline bool routeAudio(uint32_t bytes,uint32_t available) {
    return bytes==tvBuffer && available>=0x110000;
}
static_assert(soundBytes+2*tvBuffer<=0x80000,"TV exceeds offline allowance");

// EUR WA 1.5 static.crs relocates the TV constructor's literal to the
// ModuleFtr read-only segment at +0x7CCC with an eight-byte addend.
constexpr uint32_t tvImport = 0x7F2008;
constexpr uint32_t unresolved = 0x7B1C68;
constexpr uint32_t fileBytes = 0x48000;
inline bool linkedTable(uint32_t ptr) {
    // The emulator maps CROs above the static executable. Reject the
    // unresolved stub, its addend and unaligned or non-CRO addresses.
    return ptr>=0xB00000 && ptr<0x10000000 && (ptr&0xFFF)==0xCD4;
}
inline bool linkedMethod(uint32_t ptr) {
    return ptr>=0x100000 && ptr<0x10000000 && (ptr&~1u)!=unresolved &&
           (ptr&~1u)!=unresolved+8;
}
// Two-state TV, Switch and the class observed on the green lamp.
// Offsets are relative to the relocated EUR ModuleFtr mapping.
inline unsigned powerStates(uint32_t tv,uint32_t vtable,uint32_t method,uint16_t item=0) {
    if (!linkedTable(tv)) return 0;
    const uint32_t base=tv-0x2ACD4;
    if (item==0x2BA3)
        return vtable==base+0x2709C && method==base+0x6D18 ? 2 : 0;
    if ((vtable==tv && method==base+0x1C954) ||
        (vtable==base+0x2B764 && method==base+0x1E434) ||
        (vtable==base+0x25BB4 && method==base+0x46FC)) return 2;
    if (vtable==base+0x26E08 && method==base+0x684C) return 3;
    return 0;
}
inline int nextPower(unsigned states,unsigned current,uint16_t item=0) {
    // The paper tiger resets itself when its animation finishes.
    if (item==0x2BA3) return states==2 && current==0 ? 1 : -1;
    // Switch2 enters coast-down (2) and returns to 0 on its own.
    if (current>1 || (states!=2 && states!=3)) return -1;
    return current ? (states==3 ? 2 : 0) : 1;
}
// The EUR image creates two adjacent child heaps in one fixed reservation.
// Thumb MOVS r4, #units followed by LSLS r4, r4, #15.
constexpr uint32_t dllSite=0x100048, netSite=0x1000BC;
constexpr uint32_t originalInstruction=0x2437B530, originalNet=0x215800;
constexpr uint32_t transfer=0x10000;
constexpr uint32_t expandedInstruction=0x2439B530, adjustedNet=originalNet-transfer;
constexpr uint32_t dllBytes(uint32_t instruction) {
    return ((instruction>>16)&255u)<<15;
}
static_assert(dllBytes(expandedInstruction)+adjustedNet==0x3CD800, "Root budget changed");
static_assert(dllBytes(expandedInstruction)-dllBytes(originalInstruction)==transfer,
              "Heap sizes do not balance");

// Run only in the plugin's pre-start callback. Never increase DLLHeap
// unless the paired smaller NetHeap setting is verified first.
template<class Match,class Write>
bool reserveModules(Match match, Write write) {
    if (!match(dllSite,originalInstruction) || !match(netSite,originalNet) ||
        !match(0x100050,0xA10A03E4) || !match(0x11D6B4,0x3CD800) ||
        !match(0x952CB4,0) || !match(0x952CA8,0)) return false;
    write(netSite,adjustedNet);
    if (!match(netSite,adjustedNet)) return false;
    write(dllSite,expandedInstruction);
    if (match(dllSite,expandedInstruction)) return true;
    if (match(dllSite,originalInstruction)) write(netSite,originalNet);
    return false;
}
}
