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
// The launcher joint is already curved for drawing. Project its offset
// back onto the village Z axis. X is unchanged by the zero-yaw curve.
inline bool projectileTile(const Transform& joint,const Transform& frame,float pivotZ,
                           int& x,int& z) {
    const float yAxis=frame.m[6],zAxis=frame.m[10];
    const float length=yAxis*yAxis+zAxis*zAxis;
    if (!(length>0.001f)) return false;
    const float worldZ=pivotZ+((joint.m[7]-frame.m[7])*yAxis+
                              (joint.m[11]-frame.m[11])*zAxis)/length;
    const float worldX=joint.m[3];
    if (!(worldX>=0 && worldX<4096 && worldZ>=0 && worldZ<4096)) return false;
    x=int(worldX)/32;
    z=int(worldZ)/32;
    return true;
}

// The native loop player is shared with town ambience. Read its voices
// from lowest to highest priority. Keep the highest existing copy when
// two granted duplicates would crowd out a distinct third request.
struct LoopMix {
    unsigned last=0;
    bool ambient=false;
    void voice(unsigned handle,unsigned id,unsigned requested) {
        if (id==requested) last=handle;
        if ((id>=0x0100079F && id<=0x010007D0) ||
            id==0x01001033 || id==0x01001034) ambient=true;
    }
    bool yieldDuplicate(unsigned a,unsigned b) const {
        return ambient && last && last!=a && last!=b;
    }
};

// SoundObjBase uses camera X and Y for panning and distance. Match the
// house listener on a level floor, retaining height and stereo separation.
inline void furnitureListener(float* relative,const float* world,const float* listener,
                              float depthOffset=50.f) {
    const float dx=world[0]-listener[0],dy=world[1]-listener[1],dz=listener[2]-world[2];
    if (!(dx>=-4096 && dx<=4096 && dy>=-512 && dy<=512 && dz>=-4096 && dz<=4096)) return;
    relative[0]=dx;
    // SoundObjBase::Start adds 20 in town before OnEnterStage switches
    // the actor to type 3. SetPosition then adds 50. Both scale rear
    // depths by 1.7 in town. Keep the same 35 degree room projection.
    // Fit the level-floor projection to the room matrix at Z +/-63.
    const float depth=10.679245f+0.5735331f*dz+0.8191824f*dy;
    relative[1]=(depth<0 ? depth/1.7f : depth)-depthOffset;
}
// Once detached the record loop follows the room origin. The village
// has no room origin, so use the same fixed reference for every tile.
inline void detachedRecord(float* relative,float depthOffset=50.f) {
    constexpr float origin[3]={},roomListener[3]={240,0,367};
    furnitureListener(relative,origin,roomListener,depthOffset);
}
inline int fixed(float f) {
    return f>=-10000 && f<=10000 ? int(f*100) : -2147483647;
}
}
