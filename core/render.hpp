#pragma once
#include <stdint.h>

namespace outdoor {
struct Transform { float m[12]; };
struct Scale { float x,y,z; };
static_assert(sizeof(Transform)==48 && sizeof(Scale)==12, "EUR transform layout");

// One stationary floor preview on level ground. Reject cliffs and bad samples.
// Keep native yaw, basis, horizontal pivot and any above-ground animation.
inline bool alignFloor(Transform& t,float terrain,float playerY) {
    const float gap=terrain-t.m[7];
    if (!(terrain>=0 && terrain<=248 && playerY>=terrain-4 && playerY<=terrain+4 &&
          gap>=4 && gap<=128)) return false;
    t.m[7]=terrain;
    return true;
}
inline bool collapsed(Scale s) {
    return s.x>=0 && s.y>=0 && s.z>=0 && s.x<=0.01f && s.y<=0.01f && s.z<=0.01f;
}
inline int fixed(float f) {
    return f>=-10000 && f<=10000 ? int(f*100) : -2147483647;
}
}
