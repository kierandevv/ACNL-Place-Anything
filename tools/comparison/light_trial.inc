// Private EUR WA Azahar experiment. The engine creates, schedules and
// tears down both processes. Never allocate one per piece of furniture.
Hook secondPointHook;
// Experimental two-point routing. Keep unpowered models in the partition so
// toggling either device cannot transfer the other source to a fading point.
struct LampGroups {
    struct Anchor {
        float x=0, z=0;
        float distance(const float* pos) const {
            const float dx=pos[0]-x, dz=pos[2]-z;
            return dx*dx+dz*dz;
        }
    } anchor[2];
    unsigned used=0;

    unsigned select(const float* pos) {
        if (!used) {
            anchor[0].x=pos[0]; anchor[0].z=pos[2];
            used=1;
            return 0;
        }
        const float d=anchor[0].distance(pos);
        if (used==1) {
            if (d<96.f*96.f) return 0;
            anchor[1].x=pos[0]; anchor[1].z=pos[2];
            used=2;
            return 1;
        }
        return anchor[1].distance(pos)<d ? 1 : 0;
    }
};

struct LightPair {
    u32 first=0, second=0;
    outdoor::LampTransition transition;
    outdoor::NearestLamp pending;
    LampGroups groups;

    bool owns(u32 light) const {
        return light && (light==first || light==second) && matches(pointInstance,second);
    }
} lightPair;

u32 createPoints(u32 type,u32 manager,u32 arg,u32 kind) {
    const auto create=reinterpret_cast<u32(*)(u32,u32,u32,u32)>(0x529374);
    const auto primary=create(type,manager,arg,kind);
    u32 heap;
    if (!primary || !ownLight || !terrainLight || !System::IsCitra() ||
        Process::GetTitleID()!=outdoor::eurWelcome || !Process::Read32(0x952C48,heap) ||
        largestBlock(heap)<=0x20000) return primary;
    const auto extra=create(type,manager,arg,kind);
    if (!extra) return primary;
    lightPair.first=primary;
    lightPair.second=extra;
    const auto vt=*reinterpret_cast<const u32*>(extra);
    const auto enable=*reinterpret_cast<const u32*>(vt+0x44);
    reinterpret_cast<void(*)(u32,bool)>(enable)(extra,true);
    return primary;
}
