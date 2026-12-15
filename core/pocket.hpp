#pragma once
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

struct Target { int x, z; uint8_t rotation; };
inline Target front(int x, int z, uint16_t angle) {
    static const int8_t dx[] = {0,1,1,1,1,1,1,0,0,-1,-1,-1,-1,-1,-1,0};
    static const int8_t dz[] = {1,1,1,0,0,-1,-1,-1,-1,-1,-1,0,0,1,1,1};
    const unsigned dir = angle >> 12;
    return {x+dx[dir], z+dz[dir], uint8_t((((dir+2)&15)/4+2)&3)};
}
}
