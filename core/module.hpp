#pragma once
#include <stdint.h>

namespace outdoor {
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
