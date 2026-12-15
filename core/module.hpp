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
inline bool useStageBuffer(bool townRequest, uint32_t name, uint32_t alignment,
                           uint32_t available) {
    return townRequest && name==0x727446 && alignment==4096 &&
           available>=fileBytes+0x100000;
}
}
