#pragma once

namespace outdoor {
struct Transform { float m[12]; };
static_assert(sizeof(Transform)==48, "EUR transform layout");

// The camera-relative frame already contains the transformed pivot.
// Rotate the flat basis into it without adding the translation twice.
inline Transform curveModel(const Transform& flat,const Transform& frame) {
    Transform out=frame;
    for (int r=0;r<12;r+=4)
        for (int c=0;c<3;++c)
            out.m[r+c]=frame.m[r]*flat.m[c]+frame.m[r+1]*flat.m[c+4]+frame.m[r+2]*flat.m[c+8];
    return out;
}
inline int fixed(float f) {
    return f>=-10000 && f<=10000 ? int(f*100) : -2147483647;
}
}
