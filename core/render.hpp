#pragma once

namespace outdoor {
struct Transform { float m[12]; };
static_assert(sizeof(Transform)==48, "EUR transform layout");


// The zero-yaw village curve copies X unchanged. Only the pivot's Y/Z,
// camera Z and these six world-curve parameters affect the other fields.
struct CurveView {
    float cameraZ, radius, scale, slope, offset, falloff, depth;
    bool same(const CurveView& v) const {
        return cameraZ==v.cameraZ && radius==v.radius && scale==v.scale &&
               slope==v.slope && offset==v.offset && falloff==v.falloff && depth==v.depth;
    }
};

struct CurveCache {
    struct Row { float y,z; Transform frame; };
    CurveView view{};
    Row rows[16]{};
    unsigned valid=0;

    template<class Build>
    bool resolve(Transform& frame,const float* pivot,const CurveView& now,Build build) {
        const float y=pivot[1],z=pivot[2];
        if (!(z>=0 && z<4096)) { build(frame); return false; }
        if (!view.same(now)) { valid=0; view=now; }
        const unsigned i=(unsigned(z)>>5)&15;
        auto& row=rows[i];
        if ((valid&(1u<<i)) && row.y==y && row.z==z) {
            frame=row.frame;
            frame.m[3]=pivot[0];
            return true;
        }
        build(frame);
        row={y,z,frame};
        valid|=1u<<i;
        return false;
    }
};
static_assert(sizeof(CurveCache)<=1024,"Village curve cache budget");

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
